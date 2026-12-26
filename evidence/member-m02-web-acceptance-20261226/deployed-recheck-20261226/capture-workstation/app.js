"use strict";
const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="m02-token"]').content;
const vietnamese = {
  apple:"Táo", banana:"Chuối", beef:"Thịt bò", "bell pepper":"Ớt chuông", cabbage:"Bắp cải",
  carrot:"Cà rốt", chicken:"Thịt gà", chili:"Ớt", crab:"Cua", egg:"Trứng", eggplant:"Cà tím",
  garlic:"Tỏi", ginger:"Gừng", jalapeno:"Ớt jalapeño", kiwi:"Kiwi", lemon:"Chanh",
  lettuce:"Xà lách", mango:"Xoài", mushroom:"Nấm", onion:"Hành tây", oyster:"Hàu",
  pea:"Đậu Hà Lan", pork:"Thịt heo", potato:"Khoai tây", rice:"Gạo",
  salmon:"Cá hồi", shrimp:"Tôm", spinach:"Rau bina", tofu:"Đậu phụ", tomato:"Cà chua"
};
let classes = [], records = [], stream = null, busy = false;

function message(text) { $("message").textContent = text; }
function guarded(fn) {
  return async () => {
    if (busy) return;
    busy = true;
    try { await fn(); } catch (error) { message(error.message || String(error)); }
    finally { busy = false; }
  };
}
async function request(path, options = {}) {
  const response = await fetch(path, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Yêu cầu không thành công");
  return body;
}
async function post(path, body) {
  return request(path, {method:"POST", headers:{"Content-Type":"application/json", "X-M02-Token":token},
    body:JSON.stringify(body)});
}
function stopCamera() {
  if (stream) stream.getTracks().forEach(track => track.stop());
  stream = null;
  $("preview").srcObject = null;
  $("start").disabled = false;
  $("stop").disabled = true;
  $("capture").disabled = true;
}
async function startCamera() {
  if (!navigator.mediaDevices?.getUserMedia) throw new Error("Trình duyệt không hỗ trợ camera tại địa chỉ này");
  if (stream) return;
  stream = await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:"environment"}}, audio:false});
  $("preview").srcObject = stream;
  await $("preview").play();
  $("start").disabled = true;
  $("stop").disabled = false;
  $("capture").disabled = false;
  message("Camera đã mở. Kiểm tra khung hình trước khi chụp.");
}
function fullFrame() {
  const video = $("preview");
  if (!video.videoWidth || !video.videoHeight) throw new Error("Camera chưa có khung hình");
  const canvas = document.createElement("canvas");
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0);
  return new Promise((resolve, reject) => canvas.toBlob(
    blob => blob ? resolve(blob) : reject(new Error("Không đọc được ảnh")), "image/png"));
}
function encodeMetadata(value) {
  const bytes = new TextEncoder().encode(JSON.stringify(value));
  return btoa(Array.from(bytes, b => String.fromCharCode(b)).join(""));
}
async function capture() {
  if (!stream) throw new Error("Mở camera trước");
  if (!$("basis").value.trim() || !$("origin").value.trim() || !$("group").value.trim()
      || !$("permission").checked || !$("food-only").checked) {
    throw new Error("Điền nguồn, nhóm và xác nhận quyền sử dụng cùng nội dung khung hình.");
  }
  const capturedAt = new Date().toISOString();
  let blob, method = "full_camera_frame";
  const track = stream.getVideoTracks()[0];
  if ("ImageCapture" in window) {
    try {
      blob = await new ImageCapture(track).takePhoto();
      if (blob.type !== "image/jpeg" && blob.type !== "image/png") blob = null;
      else method = "camera_photo";
    } catch (_) { blob = null; }
  }
  if (!blob) blob = await fullFrame();
  const metadata = {
    captured_at:capturedAt, capture_method:method, source_use_basis_ref:$("basis").value.trim(),
    capture_origin:$("origin").value.trim(), capture_group_id:$("group").value.trim(),
    permission_confirmed:$("permission").checked, food_only_confirmed:$("food-only").checked
  };
  const record = await request("/api/capture", {method:"POST",
    headers:{"Content-Type":blob.type, "X-M02-Token":token, "X-M02-Metadata":encodeMetadata(metadata)},
    body:blob});
  await refresh(record.image_id);
  message("Đã lưu ảnh gốc cục bộ. Ảnh đang chờ gán nhãn.");
}
function makeGrid() {
  const grid = $("class-labels");
  grid.replaceChildren();
  for (const name of classes) {
    const label = document.createElement("label");
    label.textContent = (vietnamese[name] || name) + " · " + name;
    const select = document.createElement("select");
    select.dataset.className = name;
    for (const [value, text] of [["unknown","Chưa rõ"],["present","Có"],["absent","Vắng mặt"]]) {
      const opt = document.createElement("option");
      opt.value = value; opt.textContent = text; select.append(opt);
    }
    label.append(select); grid.append(label);
  }
}
function currentRecord() { return records.find(r => r.image_id === $("record").value); }
function showRecord() {
  const record = currentRecord();
  $("label-panel").hidden = !record;
  $("selected-image").hidden = !record;
  if (!record) { $("record-status").textContent = ""; return; }
  $("selected-image").src = "/api/image/" + encodeURIComponent(record.image_id);
  const review = record.reviews.at(-1);
  const values = review || record.label;
  const reviewing = Boolean(record.label);
  $("record-status").textContent = "Nhóm " + record.capture_group_id + " · " +
    (review ? (review.selected ? "Đã chọn và rà soát" : "Đã loại khỏi danh mục") :
      record.label ? "Chờ người rà soát độc lập" : "Chờ gán nhãn");
  for (const select of $("class-labels").querySelectorAll("select")) {
    select.value = values?.labels?.[select.dataset.className] || "unknown";
  }
  $("scope").value = values?.form_scope || "unknown";
  $("oos").value = values?.oos_target_description || "";
  $("oos-verified").checked = values?.oos_target_verified || false;
  for (const id of ["person","blind","independent","duplicates","selected"]) {
    if (id === "person") $(id).value = "";
    else $(id).checked = false;
  }
  $("blind-row").hidden = reviewing;
  for (const id of ["independent-row","duplicates-row","selected-row","save-review"]) $(id).hidden = !reviewing;
  $("save-label").hidden = reviewing;
  $("person").placeholder = reviewing ? "Mã của người rà soát khác" : "Mã của người gán nhãn";
}
function coverageCounts(classNames, allRecords) {
  const selected = allRecords.filter(record => {
    const review = record.reviews?.at(-1);
    return record.label?.blind_to_predictions && review?.selected && review.independent_review
      && review.duplicates_checked && review.reviewer_token !== record.label.labeler_token
      && /^[0-9a-f]{64}$/i.test(record.sha256 || "") && record.capture_group_id;
  });
  const groups = new Map(), hashes = new Map();
  for (const record of selected) {
    groups.set(record.capture_group_id, (groups.get(record.capture_group_id) || 0) + 1);
    const hash = record.sha256.toLowerCase();
    hashes.set(hash, (hashes.get(hash) || 0) + 1);
  }
  const eligible = selected.filter(record => groups.get(record.capture_group_id) === 1
    && hashes.get(record.sha256.toLowerCase()) === 1);
  const counts = Object.fromEntries(classNames.map(name => [name, {present:0, absent:0}]));
  let oos = 0;
  for (const record of eligible) {
    const review = record.reviews.at(-1);
    for (const name of classNames) {
      const value = review.labels?.[name];
      if (value === "present" || value === "absent") counts[name][value]++;
    }
    if (review.form_scope === "oos_only" && review.oos_target_verified
        && classNames.every(name => review.labels?.[name] === "absent")) oos++;
  }
  return {counts, oos, selected:eligible.length, conflicts:selected.length - eligible.length,
    awaitingReview:allRecords.filter(record => record.label && !record.reviews?.length).length,
    awaitingLabel:allRecords.filter(record => !record.label).length};
}
function renderCoverage() {
  const progress = coverageCounts(classes, records);
  $("coverage-summary").textContent = `${progress.selected} ảnh đã chọn và rà soát · `
    + `${progress.oos}/60 ảnh ngoài phạm vi · ${progress.awaitingLabel} chờ nhãn · `
    + `${progress.awaitingReview} chờ rà soát · ${progress.conflicts} ảnh trùng nhóm hoặc mã`;
  const body = $("coverage-classes");
  body.replaceChildren();
  for (const name of classes) {
    const row = document.createElement("tr");
    const heading = document.createElement("th");
    heading.scope = "row"; heading.textContent = (vietnamese[name] || name) + " · " + name;
    row.append(heading);
    for (const value of ["present", "absent"]) {
      const cell = document.createElement("td");
      cell.textContent = `${progress.counts[name][value]}/50`;
      row.append(cell);
    }
    body.append(row);
  }
}
async function refresh(selectedId) {
  const data = await request("/api/list");
  classes = data.classes; records = data.records;
  makeGrid();
  renderCoverage();
  const select = $("record");
  select.replaceChildren();
  if (!records.length) {
    const opt = document.createElement("option"); opt.value = ""; opt.textContent = "Chưa có ảnh"; select.append(opt);
  }
  for (const r of records.slice().sort((a,b) => b.received_at_utc.localeCompare(a.received_at_utc))) {
    const opt = document.createElement("option");
    opt.value = r.image_id;
    opt.textContent = r.image_id.slice(0,8) + " · " + r.capture_group_id + " · " +
      (r.reviews.length ? "đã rà" : r.label ? "chờ rà" : "chờ nhãn");
    select.append(opt);
  }
  if (selectedId && records.some(r => r.image_id === selectedId)) select.value = selectedId;
  showRecord();
}
function labelData() {
  const labels = {};
  for (const select of $("class-labels").querySelectorAll("select")) labels[select.dataset.className] = select.value;
  return {labels, form_scope:$("scope").value, oos_target_description:$("oos").value.trim(),
    oos_target_verified:$("oos-verified").checked};
}
async function saveLabel() {
  const record = currentRecord();
  if (!record) throw new Error("Chọn ảnh");
  await post("/api/label/" + record.image_id, {...labelData(), labeler_token:$("person").value.trim(),
    blind_to_predictions:$("blind").checked});
  await refresh(record.image_id);
  message("Đã khóa nhãn ban đầu. Người khác cần rà soát ảnh.");
}
async function saveReview() {
  const record = currentRecord();
  if (!record) throw new Error("Chọn ảnh");
  await post("/api/review/" + record.image_id, {...labelData(), reviewer_token:$("person").value.trim(),
    independent_review:$("independent").checked, duplicates_checked:$("duplicates").checked,
    selected:$("selected").checked});
  await refresh(record.image_id);
  message("Đã lưu biên bản rà soát.");
}
function newGroup() { $("group").value = crypto.randomUUID(); }
$("start").addEventListener("click", guarded(startCamera));
$("stop").addEventListener("click", stopCamera);
$("capture").addEventListener("click", guarded(capture));
$("new-group").addEventListener("click", newGroup);
$("record").addEventListener("change", showRecord);
$("save-label").addEventListener("click", guarded(saveLabel));
$("save-review").addEventListener("click", guarded(saveReview));
$("export").addEventListener("click", guarded(async () => {
  const result = await post("/api/export", {});
  $("summary").textContent = JSON.stringify(result, null, 2);
  message("Đã kiểm tra và xuất danh mục. Chưa chạy suy luận.");
}));
window.addEventListener("pagehide", stopCamera);
newGroup();
refresh().catch(error => message(error.message));
