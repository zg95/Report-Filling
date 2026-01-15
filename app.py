from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import List
import traceback
import os

from flask import Flask, Response, flash, redirect, render_template, request, send_file, url_for

from daily_text_parser import parse_daily_text
from report_generator import DailyRow, generate_xlsx


def create_app() -> Flask:
    app = Flask(__name__)
    # For flash() messages. In real deployments, set via env var.
    app.config["SECRET_KEY"] = "dev-secret-key-change-me"

    template_path = Path(__file__).with_name("工作日报.xlsx")

    @app.get("/")
    def index() -> str:
        # Render with one empty row by default
        return render_template(
            "index.html",
            default_title="工作日报",
            raw_text="",
            default_rows=[{"date": "", "unit": "", "content": "", "count": ""}],
        )

    @app.post("/parse")
    def parse() -> str:
        raw_text = (request.form.get("raw_text") or "").strip()
        title = (request.form.get("title") or "").strip() or "工作日报"

        if not raw_text:
            flash("请先粘贴一段日报文本再解析。", "error")
            return render_template(
                "index.html",
                default_title=title,
                raw_text="",
                default_rows=[{"date": "", "unit": "", "content": "", "count": ""}],
            )

        parsed = parse_daily_text(raw_text)
        if not parsed:
            flash("解析失败：没有识别出任何条目。你可以直接在表格里手工填写。", "error")
            return render_template(
                "index.html",
                default_title=title,
                raw_text=raw_text,
                default_rows=[{"date": "", "unit": "", "content": "", "count": ""}],
            )

        default_rows = [
            {"date": r.date, "unit": r.unit, "content": r.content, "count": (r.count or "")}
            for r in parsed
        ]
        flash(f"解析完成：识别到 {len(default_rows)} 行，可在下方表格继续编辑。", "ok")
        return render_template(
            "index.html",
            default_title=title,
            raw_text=raw_text,
            default_rows=default_rows,
        )

    @app.post("/generate")
    def generate() -> Response:
        if not template_path.exists():
            flash(f"模板文件不存在：{template_path}", "error")
            return redirect(url_for("index"))

        title = (request.form.get("title") or "").strip() or "工作日报"

        dates = request.form.getlist("date[]")
        units = request.form.getlist("unit[]")
        contents = request.form.getlist("content[]")
        counts = request.form.getlist("count[]")

        rows: List[DailyRow] = []
        for d, u, c, n in zip(dates, units, contents, counts):
            d = (d or "").strip()
            u = (u or "").strip()
            c = (c or "").strip()
            n = (n or "").strip()

            # Skip completely empty rows
            if not (d or u or c or n):
                continue

            rows.append(DailyRow(date=d, unit=u, content=c, count=n))

        if not rows:
            flash("请至少填写一行日报内容。", "error")
            return redirect(url_for("index"))

        try:
            output: BytesIO = generate_xlsx(template_path=template_path, title=title, rows=rows)
        except Exception:
            # Keep the server alive and show a friendly message.
            # The full traceback still appears in the server console.
            traceback.print_exc()
            flash("生成 xlsx 失败：模板样式复制/写入出错。请把控制台报错截图发我，我来继续修。", "error")
            return redirect(url_for("index"))
        output.seek(0)

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"工作日报_{ts}.xlsx"
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    return app


app = create_app()


if __name__ == "__main__":
    # Debug-friendly local run:
    # - http://127.0.0.1:5000
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)


