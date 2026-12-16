// Overlay for "Wilt's 100-point game": the shared documentary graphics (scenes/doc.js) over the
// Blender render, each timed to a spoken word instead of a fixed second, so the labels land on
// their words whatever voice reads the script. A graphic in topic.json takes "word" (it appears as
// that word starts, plus any "at" seconds) and "untilWord" (it fades as that word starts).
"use strict";
(() => {
  let K;

  const anchored = (scene, g) => {
    const at = g.word ? (K.wordAt(scene, g.word) ?? 0) + (g.at || 0) : g.at;
    const until = g.untilWord ? K.wordAt(scene, g.untilWord) ?? g.until : g.until;
    return { ...g, at, until };
  };

  const wordTimed = (t, scene, T) =>
    window.DOC.scene(t, { ...scene, graphics: (scene.graphics || []).map(g => anchored(scene, g)) }, T);

  window.SCENE_SETUP = k => { K = k; };
  // every scene of this topic draws the same way
  window.SCENES = new Proxy({}, { get: () => wordTimed });
})();
