// Writes three check frames per shot from the ACTIVE scene comp: <shot>-original.png (both LUT layers off),
// <shot>-input.png (AI Input on), <shot>-returned.png (both on). Quarter resolution, 55 % into each shot.
// Output: <project folder>/lut_check/<comp name>/ (performers visible - never commit). Then run scripts/qc_frames.py on it.
// Layer visibility and comp resolution are put back; nothing is saved.
(function () {
  var comp = app.project.activeItem, log = [], dir = null, grade = null, back = null;
  try {
    if (!(comp instanceof CompItem)) throw new Error("open the scene comp first");
    var shots = [], seen = {};
    for (var j = 1; j <= comp.numLayers; j++) {
      var ly = comp.layer(j);
      if (/^LogC Return \|/.test(ly.name) && ly.adjustmentLayer) back = ly;
      if (/^AI Input \|/.test(ly.name) && ly.adjustmentLayer) grade = ly;
      var m = /FlareU_[A-Z]-([A-Z]\d{2})/i.exec(ly.name) || (ly.source ? /FlareU_[A-Z]-([A-Z]\d{2})/i.exec(ly.source.name) : null);
      if (!m || seen[m[1]] || /^(BG|FG)3D/.test(ly.name)) continue;
      seen[m[1]] = true;
      shots.push({ code: m[1], t: Math.floor((ly.inPoint + 0.55 * (ly.outPoint - ly.inPoint)) / comp.frameDuration) * comp.frameDuration });
    }
    if (!grade || !back) throw new Error("LUT layers not found in " + comp.name);
    if (!shots.length) throw new Error("no FlareU shots in this comp");
    var root = app.project.file ? app.project.file.parent : Folder.temp;
    var parent = new Folder(root.fsName + "/lut_check");
    if (!parent.exists) parent.create();
    dir = new Folder(parent.fsName + "/" + comp.name.replace(/[\\\/:*?"<>|]/g, "_"));
    if (!dir.exists) dir.create();
    var modes = [["original", false, false], ["input", true, false], ["returned", true, true]];
    var res = comp.resolutionFactor, g0 = grade.enabled, b0 = back.enabled;
    app.beginUndoGroup("LUT check frames");
    try {
      comp.resolutionFactor = [4, 4];
      for (var k = 0; k < modes.length; k++) {
        grade.enabled = modes[k][1];
        back.enabled = modes[k][2];
        for (var s = 0; s < shots.length; s++) comp.saveFrameToPng(shots[s].t, new File(dir.fsName + "/" + shots[s].code + "-" + modes[k][0] + ".png"));
      }
    } finally {
      grade.enabled = g0;
      back.enabled = b0;
      comp.resolutionFactor = res;
      app.endUndoGroup();
    }
    for (var s = 0; s < shots.length; s++) log.push(shots[s].code + " t=" + shots[s].t.toFixed(3));
    log.push("DONE " + shots.length + " shots x 3 frames");
  } catch (e) { log.push("ERROR " + e.toString() + " line " + e.line); }
  if (!dir) { alert(log.join("\n")); return; }
  var f = new File(dir.fsName + "/frames_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(log.join("\n")); f.close();
})();
