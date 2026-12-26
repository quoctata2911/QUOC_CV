"""Offline report for reviewing helmet alerts alongside the annotated clip."""

from html import escape
from pathlib import Path
import re


def _time(seconds: float) -> str:
    minutes, tenths = divmod(round(seconds * 10), 600)
    hours, minutes = divmod(minutes, 60)
    prefix = f"{hours:02}:" if hours else ""
    return f"{prefix}{minutes:02}:{tenths // 10:02},{tenths % 10}"


def _card(event: dict) -> str:
    # The path is a local report asset, never an arbitrary URL from the source.
    path = str(event["evidence"]).replace("\\", "/")
    if not re.fullmatch(r"evidence/[A-Za-z0-9_-]+\.jpe?g", path, re.I):
        raise ValueError("Expected a JPEG in the report's evidence directory")
    track = int(event["track"])
    stamp = _time(float(event["seconds"]))
    plate = escape(str(event["plate"]))
    votes = int(event["plate_votes"])
    reading = f"<b>{plate}</b> · {votes} lần đọc trùng" if plate else "Chưa đọc chắc chắn"
    return f"""
    <a class="card" href="{path}" aria-label="Xem ảnh mã {track} lúc {stamp}">
      <div class="thumb"><img loading="lazy" src="{path}" alt="">
        <span>{stamp}</span></div>
      <div class="detail">
        <h3>Mã theo dõi #{track} <span aria-hidden="true">↗</span></h3>
        <p>Khung gốc {int(event['frame'])} · {int(event['positives'])} khung có dấu hiệu</p>
        <p>Điểm phát hiện đầu trần <b>{float(event['score']):.0%}</b></p>
        <p class="reading">Biển số &nbsp; {reading}</p>
      </div>
    </a>"""


def _credit(video: str, private: bool) -> str:
    if video.casefold() != "saigon.webm":
        return ""
    masks = "" if private else "che vùng ảnh, "
    return f"""
    <footer>Trích <a href="https://commons.wikimedia.org/wiki/File:Saigon_traffic-oVbn3HeLDA0.webm">Saigon traffic</a>
      của Karel Bilek, Gò Vấp, TP.HCM. Video và ảnh phái sinh dùng giấy phép
      <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.
      Bản xử lý đã lấy mẫu khung hình, {masks}vẽ khung phát hiện và bỏ âm thanh.</footer>"""


def write_report(folder: Path, summary: dict, events: list[dict]) -> None:
    """Write index.html next to cover.jpg, preview.mp4, events.csv and evidence/."""
    video = str(summary["video"])
    private = bool(summary["private"])
    mode = "Ảnh và biển số đầy đủ" if private else "Chế độ che thông tin"
    cards = "".join(_card(event) for event in sorted(events, key=lambda e: float(e["seconds"])))
    reviews = (
        f'<div class="grid">{cards}</div>'
        if cards
        else """
    <div class="empty">
      <h3>Chưa có cảnh báo trong các khung đã phân tích</h3>
      <p>Xe ở xa hoặc người bị che khuất vẫn có thể bị bỏ sót.
      Bạn có thể kiểm tra lại video và đối chiếu với bản gốc.</p>
    </div>"""
    )
    stride = int(summary["stride"])
    sampling = "Từng khung hình" if stride == 1 else f"1 trong {stride} khung hình"
    fps = f"{float(summary['fps']):.2f}".rstrip("0").rstrip(".").replace(".", ",")
    elapsed = f"{float(summary['elapsed_seconds']):.1f}".replace(".", ",")
    page = f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Rà soát mũ bảo hiểm · {escape(video)}</title>
  <style>{_STYLE}</style>
</head>
<body><main>
  <header><strong><i aria-hidden="true"></i>QUOC CV</strong><span>{mode}</span></header>
  <h1>Rà soát việc đội mũ bảo hiểm</h1>
  <p class="source">{escape(video)} &nbsp;·&nbsp; {fps} hình/giây &nbsp;·&nbsp; {sampling}</p>
  <div class="overview">
    <section class="footage" aria-label="Video đã xử lý">
      <video controls preload="none" poster="cover.jpg" playsinline src="preview.mp4"></video>
      <div class="links"><a href="cover.jpg">Mở ảnh toàn cảnh</a>
        <a href="preview.mp4" download>Tải video MP4 ↓</a>
        <a href="events.csv" download>Tải bảng CSV ↓</a></div>
      <p class="hint">Nếu trình duyệt không phát được video, hãy tải tệp MP4 và mở bằng trình phát trên máy.</p>
    </section>
    <aside>
      <p class="eyebrow">KẾT QUẢ PHÂN TÍCH</p>
      <div class="total"><b>{int(summary['alerts'])}</b> cảnh báo cần xem lại</div>
      <dl>
        <div><dt>Khung đã xử lý</dt><dd>{int(summary['frames']):,}</dd></div>
        <div><dt>Mã theo dõi xe</dt><dd>{int(summary['tracks']):,}</dd></div>
        <div><dt>Biển số đọc trùng nhiều lần</dt><dd>{int(summary['plates_confirmed'])}</dd></div>
        <div><dt>Thời gian xử lý</dt><dd>{elapsed} giây</dd></div>
      </dl>
      <p class="hint">Một xe có thể được gán nhiều mã nếu mất dấu. Các lần đọc trùng vẫn có thể sai.</p>
    </aside>
  </div>
  <section class="review">
    <h2>Cảnh báo theo thời gian</h2>
    <p>Đối chiếu người lái, người ngồi sau và biển số của cùng xe. Mỗi cảnh báo chỉ là gợi ý để kiểm tra.</p>
    {reviews}
    <p class="hint">Thời điểm và số khung tính từ đầu video gốc, bắt đầu từ 0.
      Điểm phát hiện thể hiện mức tin cậy của mô hình khi nhận diện đầu trần.
      Hình ảnh có thể chưa đủ để đánh giá quai mũ hoặc quy chuẩn của mũ.</p>
  </section>
  {_credit(video, private)}
</main>
<dialog aria-label="Xem lại khung hình">
  <form method="dialog"><button autofocus>Đóng ×</button></form>
  <img alt="Khung hình được chọn"><div class="caption"></div>
</dialog>
<script>
  const viewer = document.querySelector('dialog');
  for (const link of document.querySelectorAll('.card')) {{
    link.addEventListener('click', event => {{
      if (!viewer.showModal || event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      document.querySelector('video').pause();
      viewer.querySelector('img').src = link.href;
      viewer.querySelector('.caption').textContent =
        link.getAttribute('aria-label') + ' · ' + link.querySelector('.reading').innerText;
      viewer.showModal();
    }});
  }}
</script>
</body></html>"""
    (folder / "index.html").write_text(page, encoding="utf-8")


_STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f3f5f3;color:#172e34;font:16px/1.55 'Segoe UI',Arial,sans-serif}
main{max-width:1210px;margin:auto;padding:28px 5% 40px}
header,.links,.total,dl div,h3{display:flex;align-items:center;justify-content:space-between;gap:12px}
header{border-bottom:1px solid #cdd8d5;padding-bottom:20px;font-size:.9rem;color:#456060}
header strong{letter-spacing:.12em;color:#163c41;white-space:nowrap}
header i{display:inline-block;width:22px;height:15px;border:4px solid #008271;
  border-radius:12px 12px 2px 2px;margin-right:9px;vertical-align:-2px}
header span{text-align:right}
h1,h2,h3,p,dl,dd{margin:0}
h1,h2,h3{line-height:1.23;letter-spacing:-.025em}
h1{margin:30px 0 8px;font-size:clamp(1.8rem,4vw,2.8rem)}
h2{font-size:1.5rem;margin-bottom:8px}
h3{font-size:1.1rem}
p{color:#465e65}
.source,.hint,footer{overflow-wrap:anywhere}
.source{margin-bottom:26px}
.overview{display:grid;grid-template-columns:1.85fr 1fr;gap:24px;align-items:start}
video,.card,.empty,aside,dialog{border-radius:14px}
video,.thumb{width:100%;aspect-ratio:16/9;background:#11292f;display:block;object-fit:contain}
a{color:#006c5d;text-decoration-thickness:1px;text-underline-offset:3px}
a:focus-visible,button:focus-visible{outline:3px solid #dd7700;outline-offset:4px}
.links{justify-content:flex-start;flex-wrap:wrap;gap:12px 22px;margin:14px 0 6px;font-weight:600;font-size:.94rem}
.hint,footer{font-size:.87rem;color:#53686f}
aside{background:#13353c;color:#fff;padding:24px}
aside p.eyebrow{color:#92d8c7;font-size:.78rem;font-weight:700;letter-spacing:.12em}
.total{justify-content:flex-start;line-height:1.2;margin:12px 0 20px;font-size:1.12rem;font-weight:600}
.total b{font-size:3.5rem;color:#ffdb90;line-height:1}
dl div{border-top:1px solid #34525a;padding:10px 0;font-size:.94rem}
dd{font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap}
aside .hint{color:#c4d8d8;margin-top:12px}
.review{margin-top:32px}
.empty,.card{background:#fff;border:1px solid #dbe3e1;overflow:hidden}
.empty{padding:24px;margin:18px 0}
.empty p,.detail p{margin-top:7px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(306px,100%),1fr));gap:16px;margin:18px 0}
.card{display:block;max-width:520px;color:inherit;text-decoration:none}
.card:hover{border-color:#087868}
.thumb{position:relative}
.thumb img{width:100%;height:100%;display:block;object-fit:contain;position:absolute}
.thumb span{position:absolute;bottom:9px;left:10px;color:#fff;background:#10272de6;
  border-radius:6px;padding:3px 9px;font:600 .92rem/1.5 Consolas,monospace}
.detail{padding:16px;font-size:.92rem}
.reading{border-top:1px solid #dbe3e1;padding-top:9px}
.reading b,h3 span{color:#006c5d}
footer{border-top:1px solid #cdd8d5;padding-top:18px;margin-top:28px}
dialog{border:0;background:#11292f;color:#fff;padding:14px;max-width:94vw}
dialog::backdrop{background:#06171dcc}
dialog img{display:block;max-width:100%;max-height:72vh;margin:auto}
dialog button{font:inherit;color:#fff;background:#285057;padding:5px 14px;border:0;
  border-radius:6px;cursor:pointer;display:block;margin:0 0 10px auto}
.caption{text-align:center;padding-top:10px}
@media(max-width:860px){.overview{grid-template-columns:1fr}main{padding-top:16px}aside{padding:18px}}
"""
