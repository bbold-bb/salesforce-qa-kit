import fs from 'fs';
import path from 'path';
import os from 'os';
import crypto from 'crypto';
import { execFileSync } from 'child_process';

// Dead time in a video: a wait the script marks as waiting, such as a mail arriving, the email
// switch in Setup or a page loading, is cut down to a second at each end once the run is over. Nothing else is cut, so
// cards, results and the time Salesforce takes to do what a step clicked stay whole. The uncut video is kept on this machine.
const KEEP = 1; // seconds left at each end of a wait
type Cut = { from: number; to: number };
// A cue is a moment to sound: a title card coming up, or (with the voice) a line said as the flow changes people.
// say is the line the voice speaks there, and room how many seconds it has before the screen moves on.
type Cue = { t: number; say?: string; room: number };
type Video = { file: string; startedAt: number; cuts: Cut[]; cards: Cue[] };
const videos: Video[] = [];
let recording: Video | null = null;

export function videoStarted(file: string) {
  recording = { file, startedAt: Date.now(), cuts: [], cards: [] };
  videos.push(recording);
}
export function videoStopped() {
  recording = null;
}

// Sound, only when a run asks for it: videos are silent unless QA_AUDIO is set.
// QA_AUDIO=chime: a chime as each title card comes up, so a sound pulls a viewer's attention back to the video.
// QA_AUDIO=voice: the cards read aloud in a cloned voice (lib/narrate.py): the opening card, each step's title, and
// who the flow moves to when it changes people. Any other value stops the run here, before anything runs.
const AUDIO = (process.env.QA_AUDIO ?? '').trim().toLowerCase();
if (AUDIO && !['chime', 'voice', 'off'].includes(AUDIO)) throw new Error(`QA_AUDIO=${process.env.QA_AUDIO} isn't known: use chime or voice, or leave it unset for no sound.`);
const CHIME = AUDIO === 'chime';
export const VOICE = AUDIO === 'voice';
const withAudio = new Set<string>();

// The voice: Chatterbox in its own Python, cloning a voice sample the project supplies (README, Voice narration). Each line
// is spoken once and kept in VOICE_CACHE by its wording and the sample, so a recorded round reuses what its rehearsal
// already spoke. QA_VOICE_SAMPLE has no default; a missing sample or Python stops the run before anything runs, rather
// than leaving a silent video.
const home = os.homedir();
const VOICE_PYTHON = process.env.QA_VOICE_PYTHON || path.join(home, '.cache', 'chatterbox-venv', 'bin', 'python');
const VOICE_SAMPLE = process.env.QA_VOICE_SAMPLE ?? '';
const VOICE_CACHE = path.join(home, '.cache', 'qa-voice');
if (VOICE) for (const [what, p] of [['QA_VOICE_PYTHON (Chatterbox\'s Python)', VOICE_PYTHON], ['QA_VOICE_SAMPLE (the voice sample)', VOICE_SAMPLE]])
  if (!p || !fs.existsSync(p)) throw new Error(`QA_AUDIO=voice needs ${what}: ${p || 'not set'}${p ? " isn't there" : ''}. Nothing ran.`);
const voiceKey = (text: string) => crypto.createHash('sha256').update(`${path.basename(VOICE_SAMPLE)}\n${text}`).digest('hex').slice(0, 20);
const clipFor = (text: string) => path.join(VOICE_CACHE, `${voiceKey(text)}.wav`);
const spoken = new Set<string>(); // every line this run would say, video or not, so a rehearsal speaks them ahead

// Notes the moment a title card comes up in the video being recorded, with the line to say there and how long the card stays.
export function cardShown(say?: string, ms = 6000) {
  if (VOICE && say) spoken.add(say);
  if (recording) recording.cards.push({ t: (Date.now() - recording.startedAt) / 1000, say: VOICE ? say : undefined, room: ms / 1000 });
}

// A line said with no card, such as who the flow moves to. Only the voice says it; the chime doesn't sound for it.
export function sayNow(say: string, room = 4) {
  if (!VOICE) return;
  spoken.add(say);
  if (recording) recording.cards.push({ t: (Date.now() - recording.startedAt) / 1000, say, room });
}

// Speaks every line not yet in the cache, in one go so the model loads once. A rehearsal does this too, with no video,
// so the recorded round finds its lines ready. If it fails, the videos lack the missing lines and the run goes on.
function makeVoice(): string[] {
  const missing = [...spoken].filter((t) => !fs.existsSync(clipFor(t)));
  spoken.clear();
  if (!missing.length) return [];
  console.log(`Speaking ${missing.length} narration line${missing.length === 1 ? '' : 's'} in the cloned voice (new wording; a line is spoken once and kept)...`);
  const jobs = path.join(VOICE_CACHE, `jobs-${process.pid}.json`);
  fs.mkdirSync(VOICE_CACHE, { recursive: true });
  fs.writeFileSync(jobs, JSON.stringify(missing.map((text) => ({ text, out: clipFor(text) }))));
  try {
    execFileSync(VOICE_PYTHON, [path.join(__dirname, 'narrate.py'), jobs, VOICE_SAMPLE], { stdio: ['ignore', 'inherit', 'ignore'], timeout: 45 * 60 * 1000 });
    return [];
  } catch (e: any) {
    const left = missing.filter((t) => !fs.existsSync(clipFor(t))).length;
    return [`${left} narration line${left === 1 ? '' : 's'} not spoken: the voice model failed (${String(e?.message).split('\n')[0]})`];
  } finally {
    fs.rmSync(jobs, { force: true });
  }
}

const seconds = (file: string) => Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString().trim());

// Where a moment of the recording lands once the waits are cut: earlier by every stretch dropped before it.
function cutTime(t: number, drop: Cut[]): number {
  let shift = 0;
  for (const d of drop) {
    if (d.to <= t) shift += d.to - d.from;
    else if (d.from < t) return d.from - shift;
  }
  return t - shift;
}

// Adds a sound track to a finished video: a soft bell at each card, silence otherwise. Its level, peaking at about
// -24 dB, was picked from louder samples as enough to pull attention back without startling. The picture isn't re-encoded.
function addChimes(file: string, at: number[]): boolean {
  const n = at.length;
  const bell = 'aevalsrc=0.05*sin(2*PI*880*t)*exp(-5*t)+0.022*sin(2*PI*1760*t)*exp(-9*t):s=48000:d=1.2';
  const filter = n
    ? `${bell},asplit=${n}${at.map((_, i) => `[c${i}]`).join('')};` +
      at.map((s, i) => `[c${i}]adelay=${Math.max(0, Math.round(s * 1000))}:all=1[d${i}]`).join(';') + ';' +
      at.map((_, i) => `[d${i}]`).join('') + `amix=inputs=${n}:normalize=0:duration=longest,apad[a]`
    : 'anullsrc=r=48000:cl=mono[a]';
  return addTrack(file, [], filter, 'chime');
}

// Gives a finished video the sound track the filter makes from the extra inputs (input 0 is the video). The picture is copied.
function addTrack(file: string, inputs: string[], filter: string, what: string): boolean {
  const out = `${file}.${what}.webm`;
  try {
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', file, ...inputs.flatMap((i) => ['-i', i]), '-filter_complex', filter, '-map', '0:v', '-map', '[a]',
      '-c:v', 'copy', '-c:a', 'libopus', '-b:a', '64k', '-shortest', out], { stdio: ['ignore', 'ignore', 'pipe'], maxBuffer: 64 * 1024 * 1024 });
    fs.renameSync(out, file);
    withAudio.add(file);
    return true;
  } catch (e: any) {
    fs.rmSync(out, { force: true });
    console.log(`Video ${path.basename(file)} has no ${what}: ffmpeg couldn't add it (${String(e?.stderr ?? e?.message).split('\n')[0]}).`);
    return false;
  }
}

// Lays each cue's spoken line under the video where it lands. A line longer than its room (until the card goes, or the
// next cue) is sped up, to at most 1.3 times; one still too long is noted in the run summary and plays over what follows.
function addVoice(file: string, cues: Cue[]): { ok: boolean; said: number; long: string[] } {
  const said = cues.filter((c) => c.say && fs.existsSync(clipFor(c.say)));
  const long: string[] = [];
  const parts = said.map((c, i) => {
    const next = said[i + 1]?.t ?? Infinity;
    const room = Math.max(1, Math.min(c.room, next - c.t - 0.2));
    const length = seconds(clipFor(c.say!));
    const tempo = Math.min(1.3, length / room);
    if (length / 1.3 > room) long.push(`"${c.say}" (${length.toFixed(1)} s for ${room.toFixed(1)} s)`);
    return `[${i + 1}:a]aresample=48000${tempo > 1 ? `,atempo=${tempo.toFixed(3)}` : ''},adelay=${Math.max(0, Math.round(c.t * 1000))}:all=1[d${i}]`;
  });
  const filter = said.length
    ? parts.join(';') + ';' + said.map((_, i) => `[d${i}]`).join('') + `amix=inputs=${said.length}:normalize=0:duration=longest,apad[a]`
    : 'anullsrc=r=48000:cl=mono[a]';
  return { ok: addTrack(file, said.map((c) => clipFor(c.say!)), filter, 'voice'), said: said.length, long };
}

// Runs a wait that's nothing to watch. Outside a video it only runs it.
export async function waiting<T>(wait: () => Promise<T>): Promise<T> {
  const video = recording;
  const from = Date.now();
  try {
    return await wait();
  } finally {
    if (video) video.cuts.push({ from: (from - video.startedAt) / 1000, to: (Date.now() - video.startedAt) / 1000 });
  }
}

// The cuts as stretches to drop: waits that overlap or touch count as one, and only what's left after KEEP at each end goes.
export function dropped(cuts: Cut[]): Cut[] {
  const merged: Cut[] = [];
  for (const c of [...cuts].sort((a, b) => a.from - b.from)) {
    const last = merged[merged.length - 1];
    if (last && c.from <= last.to + 0.5) last.to = Math.max(last.to, c.to);
    else merged.push({ ...c });
  }
  return merged.map((c) => ({ from: c.from + KEEP, to: c.to - KEEP })).filter((c) => c.to - c.from >= 1);
}

// A flow that moves between two people's pages (a chat visitor and the agent, say) records each page as a part, since a
// recording follows one page; the parts are joined, in order, into the flow's one video once they're cut.
const parts = new Map<string, string[]>();
export function videoPart(finalFile: string, partFile: string) {
  if (!parts.has(finalFile)) parts.set(finalFile, []);
  parts.get(finalFile)!.push(partFile);
}

function joinParts(uncutDir: string): string[] {
  const lines: string[] = [];
  for (const [finalFile, files] of parts) {
    const present = files.filter((f) => fs.existsSync(f));
    if (!present.length) continue;
    const name = path.basename(finalFile);
    try {
      const inputs = present.flatMap((f) => ['-i', f]);
      const sound = present.every((f) => withAudio.has(f));
      const filter = present.map((_, i) => `[${i}:v]fps=25,scale=1600:1000,setsar=1,setpts=PTS-STARTPTS[v${i}]` +
        (sound ? `;[${i}:a]aresample=48000,asetpts=PTS-STARTPTS[a${i}]` : '')).join(';') + ';' +
        present.map((_, i) => `[v${i}]` + (sound ? `[a${i}]` : '')).join('') +
        `concat=n=${present.length}:v=1:a=${sound ? 1 : 0}[out]` + (sound ? '[aout]' : '');
      execFileSync('ffmpeg', ['-v', 'error', '-y', ...inputs, '-filter_complex', filter, '-map', '[out]', ...(sound ? ['-map', '[aout]', '-c:a', 'libopus', '-b:a', '64k'] : []),
        '-c:v', 'libvpx-vp9', '-crf', '31', '-b:v', '0',
        '-deadline', 'realtime', '-cpu-used', '5', '-row-mt', '1', finalFile], { stdio: ['ignore', 'ignore', 'pipe'], maxBuffer: 64 * 1024 * 1024 });
      const keep = path.join(uncutDir, 'parts');
      fs.mkdirSync(keep, { recursive: true });
      for (const f of present) fs.renameSync(f, path.join(keep, path.basename(f)));
      lines.push(`${name}: joined from ${present.length} parts (the pages of each person in the flow)`);
    } catch (e: any) {
      console.log(`Video ${name} not joined: ffmpeg failed (${String(e?.stderr ?? e?.message).split('\n')[0]}); its parts stay in videos/.`);
    }
  }
  parts.clear();
  return lines;
}

// Cuts each of the run's videos. Returns a line for the run summary per video that was cut. Without ffmpeg, or if it fails,
// the video stays as recorded.
export function cutVideos(uncutDir: string): string[] {
  const lines: string[] = VOICE ? makeVoice() : [];
  for (const v of videos.splice(0)) {
    if (!fs.existsSync(v.file)) continue;
    const name = path.basename(v.file);
    const part = /\.part\d+\.webm$/.test(name);
    const applied = cutOne(v, uncutDir, lines);
    if (CHIME && addChimes(v.file, v.cards.map((c) => cutTime(c.t, applied))) && !part)
      lines.push(`${name}: a chime at each of its ${v.cards.length} title card${v.cards.length === 1 ? '' : 's'}`);
    if (VOICE) {
      const r = addVoice(v.file, v.cards.map((c) => ({ ...c, t: cutTime(c.t, applied) })));
      if (r.ok) lines.push(`${path.basename(v.file)}: ${r.said} line${r.said === 1 ? '' : 's'} read aloud in the cloned voice`);
      for (const l of r.long) lines.push(`${path.basename(v.file)}: a line longer than its card, ${l}`);
    }
  }
  return [...lines, ...joinParts(uncutDir)];
}

// Cuts one video's waits. Returns the stretches it dropped: none when there was nothing to cut or ffmpeg failed.
function cutOne(v: Video, uncutDir: string, lines: string[]): Cut[] {
  const drop = dropped(v.cuts);
  if (!drop.length) return [];
  const name = path.basename(v.file);
  const keep: string[] = [];
  let at = 0;
  for (const d of drop) { keep.push(`trim=${at.toFixed(2)}:${d.from.toFixed(2)}`); at = d.to; }
  keep.push(`trim=start=${at.toFixed(2)}`);
  const filter = `[0:v]fps=25,split=${keep.length}${keep.map((_, i) => `[s${i}]`).join('')};` +
    keep.map((k, i) => `[s${i}]${k},setpts=PTS-STARTPTS[k${i}]`).join(';') + ';' + keep.map((_, i) => `[k${i}]`).join('') + `concat=n=${keep.length}[out]`;
  const out = `${v.file}.cut.webm`;
  try {
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', v.file, '-filter_complex', filter, '-map', '[out]', '-c:v', 'libvpx-vp9', '-crf', '31', '-b:v', '0',
      '-deadline', 'realtime', '-cpu-used', '5', '-row-mt', '1', out], { stdio: ['ignore', 'ignore', 'pipe'], maxBuffer: 64 * 1024 * 1024 });
    fs.mkdirSync(uncutDir, { recursive: true });
    fs.renameSync(v.file, path.join(uncutDir, name));
    fs.renameSync(out, v.file);
    const seconds = Math.round(drop.reduce((n, d) => n + d.to - d.from, 0));
    lines.push(`${name}: ${seconds} seconds of waiting cut, in ${drop.length} place${drop.length === 1 ? '' : 's'} (mail arriving, the email setting, pages loading)`);
    return drop;
  } catch (e: any) {
    fs.rmSync(out, { force: true });
    console.log(`Video ${name} left as recorded: ffmpeg couldn't cut it (${String(e?.stderr ?? e?.message).split('\n')[0]}).`);
    return [];
  }
}
