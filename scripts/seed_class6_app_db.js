/* Writes an app bundle (default output/class6_app_bundle.json; BUNDLE_FILE for any other, e.g. from the studio's Publish button)
 * into the Conceptly app's Postgres through its Prisma client. Topics may carry their own public videoUrl.
 *
 *   node scripts/seed_class6_app_db.js                          DRY RUN: writes everything inside a transaction, reads it back, then rolls it back
 *   VIDEO_BASE_URL=https://.../class6 node scripts/seed_class6_app_db.js --apply [--limit N]
 *                                                               really writes; needs the public base URL where the mp4 files are hosted
 *
 * Idempotent (upserts by id), so a re-run only updates. Credentials come from the app's own apps/backend/.env and are never printed.
 * APP_BACKEND_DIR overrides the default location of the app (../Conceptly/apps/backend next to this repo).
 */
const path = require("path");
const fs = require("fs");
const { spawnSync } = require("child_process");

const appDir = process.env.APP_BACKEND_DIR || path.resolve(__dirname, "..", "..", "Conceptly", "apps", "backend");
process.chdir(appDir); // Prisma reads DATABASE_URL from apps/backend/.env
const { PrismaClient } = require(require.resolve("@prisma/client", { paths: [appDir, path.resolve(appDir, "..", "..")] }));

const apply = process.argv.includes("--apply");
const limitArg = process.argv.indexOf("--limit");
const limit = limitArg > -1 ? parseInt(process.argv[limitArg + 1], 10) : 0;
const base = (process.env.VIDEO_BASE_URL || "").replace(/\/$/, "");
const bundleFile = process.env.BUNDLE_FILE ? path.resolve(process.env.BUNDLE_FILE) : path.resolve(__dirname, "..", "output", "class6_app_bundle.json");   // any class or book: the studio's Publish button passes its own bundle
const bundle = JSON.parse(fs.readFileSync(bundleFile, "utf8"));
const ROLLBACK = "dry-run rollback";

async function write(tx, topicsToWrite, videoUrlFor) {
  const s = bundle.subject;
  await tx.subject.upsert({ where: { id: s.id }, update: { name: s.name, labelEn: s.labelEn, labelHi: s.labelHi, examType: s.examType, classLevel: s.classLevel, iconName: s.iconName }, create: s });
  const chapterIds = new Set();
  for (const c of bundle.chapters) {
    const mine = c.topics.filter((t) => topicsToWrite.has(t.id));
    if (!mine.length) continue;
    chapterIds.add(c.id);
    const row = { subjectId: s.id, titleEn: c.titleEn, titleHi: c.titleHi, order: c.order };
    await tx.chapter.upsert({ where: { id: c.id }, update: row, create: { id: c.id, ...row } });
    for (const t of mine) {
      const topic = { chapterId: c.id, title: t.title, difficulty: t.difficulty, cheatSheetJson: JSON.stringify(t.cheatSheet) };
      await tx.topic.upsert({ where: { id: t.id }, update: topic, create: { id: t.id, ...topic } });
      const r = t.reel;
      const reel = { topicId: t.id, title: r.title, videoUrl: videoUrlFor(t), durationSec: r.durationSec, keyTakeaway: r.keyTakeaway, summaryNotesJson: JSON.stringify(r.summaryNotes), interviewPitch: r.interviewPitch };
      await tx.reel.upsert({ where: { id: r.id }, update: reel, create: { id: r.id, ...reel } });
      for (const q of t.quiz) {
        const row2 = { topicId: t.id, reelId: r.id, text: q.text, optionsJson: JSON.stringify(q.options), correctOptionId: q.correctOptionId, explanation: q.explanation, order: q.order };
        await tx.quizQuestion.upsert({ where: { id: q.id }, update: row2, create: { id: q.id, ...row2 } });
      }
    }
  }
}

(async () => {
  const all = bundle.chapters.flatMap((c) => c.topics);
  const chosen = new Set((limit ? all.slice(0, limit) : all).map((t) => t.id));
  if (apply && !base && all.some((t) => !t.videoUrl)) { console.error("refusing: set VIDEO_BASE_URL to the public folder that holds the mp4 files (or give each topic a videoUrl)"); process.exit(2); }
  if (apply) {
    for (const t of all.filter((x) => chosen.has(x.id))) {   // every video must really be reachable before a row points at it
      const u = t.videoUrl || `${base}/${t.videoFile}`;
      const res = await fetch(u, { method: "HEAD" });
      if (!res.ok) { console.error(`refusing: ${u} answered ${res.status}`); process.exit(2); }
    }
  }
  const videoUrlFor = (t) => (apply ? (t.videoUrl || `${base}/${t.videoFile}`) : `https://dry-run.invalid/${t.videoFile}`);
  const prisma = new PrismaClient({ datasourceUrl: process.env.DIRECT_URL || undefined });
  const before = { subjects: await prisma.subject.count(), chapters: await prisma.chapter.count(), topics: await prisma.topic.count(), reels: await prisma.reel.count(), quizQuestions: await prisma.quizQuestion.count() };
  console.log("before:", before);
  try {
    await prisma.$transaction(async (tx) => {
      await write(tx, chosen, videoUrlFor);
      const inside = { subjects: await tx.subject.count(), chapters: await tx.chapter.count(), topics: await tx.topic.count(), reels: await tx.reel.count(), quizQuestions: await tx.quizQuestion.count() };
      const sample = await tx.reel.findFirst({ where: { id: all.find((t) => chosen.has(t.id)).reel.id }, include: { topic: { include: { chapter: { include: { subject: true } } } } } });
      console.log(apply ? "after write (committing):" : "inside the transaction (will roll back):", inside);
      console.log("read-back:", sample.title, "|", sample.topic.chapter.titleEn, "|", sample.topic.chapter.subject.name, "|", sample.durationSec + "s");
      if (!apply) throw new Error(ROLLBACK);
    }, { timeout: 120000, maxWait: 30000 });
    console.log("committed", chosen.size, "topics");
    if (apply) {   // the app lists only what its catalog index shows: ask it to rebuild and confirm every topic written is visible
      const studio = path.resolve(__dirname, "..");
      const written = all.filter((t) => chosen.has(t.id)).map((t) => ({ id: t.id, reelId: t.reel.id, quizCount: t.quiz.length }));
      const expectFile = path.join(studio, "output", "last_publish.json");
      fs.mkdirSync(path.dirname(expectFile), { recursive: true });
      fs.writeFileSync(expectFile, JSON.stringify({ topics: written }));
      const py = process.env.STUDIO_PYTHON || path.join(studio, "venv", "bin", "python");
      const r = spawnSync(py, [path.join(__dirname, "sync_catalog.py"), "--expect", expectFile, "--refresh", "--wait", "120"], { cwd: studio, stdio: "inherit" });
      if (r.status !== 0) { console.error("WARNING: the rows are saved but are not (yet) visible in the app's live catalog; see above."); process.exitCode = 3; }
    }
  } catch (e) {
    if (e.message !== ROLLBACK) { console.error("FAILED, nothing was saved:", String(e.message).split("\n").slice(-4).join(" ").slice(0, 400)); await prisma.$disconnect(); process.exit(1); }
    const after = { subjects: await prisma.subject.count(), chapters: await prisma.chapter.count(), topics: await prisma.topic.count(), reels: await prisma.reel.count(), quizQuestions: await prisma.quizQuestion.count() };
    console.log("after rollback:", after, JSON.stringify(after) === JSON.stringify(before) ? "(unchanged: nothing was saved)" : "(WARNING: counts changed)");
  }
  await prisma.$disconnect();
})();
