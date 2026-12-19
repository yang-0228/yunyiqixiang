"""CSV, Excel and PDF export services."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Any
from xml.sax.saxutils import escape

import pandas as pd
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.errors import ValidationError


@dataclass(frozen=True)
class ExportArtifact:
    content: bytes
    mimetype: str
    filename: str


class ExportService:
    FORMATS = {
        "csv": "text/csv; charset=utf-8",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "pdf": "application/pdf",
    }

    def weather_export(self, payload: dict[str, Any], export_format: str) -> ExportArtifact:
        if export_format not in self.FORMATS:
            raise ValidationError("导出格式必须是 csv、xlsx 或 pdf。")
        data = payload["data"]
        city = data["city"]["name"]
        filename = f"{city}_天气与穿衣建议.{export_format}"
        if export_format == "csv":
            content = self._csv(data)
        elif export_format == "xlsx":
            content = self._excel(data)
        else:
            content = self._pdf(data, payload.get("meta", {}))
        return ExportArtifact(content, self.FORMATS[export_format], filename)

    def wardrobe_export(
        self, items: list[dict[str, Any]], export_format: str = "xlsx"
    ) -> ExportArtifact:
        if export_format not in {"xlsx", "csv"}:
            raise ValidationError("衣橱导出格式必须是 xlsx 或 csv。")
        rows = []
        for item in items:
            rows.append(
                {
                    "名称": item.get("name"),
                    "类别": item.get("category"),
                    "保暖等级": item.get("warmth_level"),
                    "防雨性": item.get("rain_proof"),
                    "颜色": "、".join(item.get("colors", [])),
                    "适合季节": "、".join(item.get("seasons", [])),
                    "使用场景": "、".join(item.get("scenarios", [])),
                    "备注": item.get("notes", ""),
                }
            )
        frame = _sanitize_frame(pd.DataFrame(rows))
        if export_format == "csv":
            return ExportArtifact(
                ("\ufeff" + frame.to_csv(index=False)).encode("utf-8"),
                self.FORMATS["csv"],
                "数字衣橱.csv",
            )
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            frame.to_excel(writer, sheet_name="数字衣橱", index=False)
            _style_excel(writer.book)
        return ExportArtifact(
            buffer.getvalue(),
            self.FORMATS["xlsx"],
            "数字衣橱.xlsx",
        )

    def trip_export(
        self, trip: dict[str, Any], export_format: str = "xlsx"
    ) -> ExportArtifact:
        if export_format != "xlsx":
            raise ValidationError("旅行计划导出格式必须是 xlsx。")
        daily_rows = []
        for day in trip.get("daily_forecast", []):
            recommendation = day.get("recommendation", {})
            daily_rows.append(
                {
                    "日期": day.get("date"),
                    "天气": day.get("weather"),
                    "最低温(°C)": day.get("temp_min_c"),
                    "最高温(°C)": day.get("temp_max_c"),
                    "降水概率(%)": day.get("precipitation_probability_pct"),
                    "穿衣等级": recommendation.get("thermal_level"),
                    "穿衣标签": recommendation.get("thermal_label"),
                }
            )
        packing_rows = [
            {
                "分类": item.get("category"),
                "物品": item.get("label"),
                "数量": item.get("quantity"),
                "已勾选": "是" if item.get("is_checked") else "否",
            }
            for item in trip.get("packing_items", [])
        ]
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            _sanitize_frame(pd.DataFrame(daily_rows)).to_excel(
                writer, sheet_name="每日建议", index=False
            )
            _sanitize_frame(pd.DataFrame(packing_rows)).to_excel(
                writer, sheet_name="行李清单", index=False
            )
            _style_excel(writer.book)
        city = trip.get("destination_city", {}).get("name", "旅行")
        return ExportArtifact(
            buffer.getvalue(),
            self.FORMATS["xlsx"],
            f"{city}_旅行穿搭与清单.xlsx",
        )

    def _csv(self, data: dict[str, Any]) -> bytes:
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(["城市", data["city"]["name"]])
        current = data["current"]
        writer.writerow(["当前时间", _safe(current.get("time"))])
        writer.writerow(["天气", _safe(current.get("weather_condition"))])
        writer.writerow(["温度(°C)", current.get("temperature_c")])
        writer.writerow(["体感温度(°C)", current.get("apparent_temperature_c")])
        writer.writerow(["相对湿度(%)", current.get("relative_humidity_pct")])
        writer.writerow(["风速(km/h)", current.get("wind_speed_kmh")])
        comfort = data.get("comfort", {})
        writer.writerow(["舒适度", comfort.get("score")])
        writer.writerow(["舒适等级", _safe(comfort.get("level"))])
        writer.writerow([])
        writer.writerow(["穿衣建议"])
        for category, values in data.get("recommendation", {}).get("items", {}).items():
            writer.writerow([_safe(category), _safe("、".join(values))])
        writer.writerow([])
        writer.writerow(["推荐理由"])
        for reason in data.get("recommendation", {}).get("reasons", []):
            writer.writerow([_safe(reason.get("text"))])
        return ("\ufeff" + stream.getvalue()).encode("utf-8")

    def _excel(self, data: dict[str, Any]) -> bytes:
        current = _sanitize_frame(pd.DataFrame([data["current"]]))
        hourly = _sanitize_frame(pd.DataFrame(data.get("hourly", [])))
        daily = _sanitize_frame(pd.DataFrame(data.get("daily", [])))
        reasons = _sanitize_frame(
            pd.DataFrame(data.get("recommendation", {}).get("reasons", []))
        )
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            current.to_excel(writer, sheet_name="当前天气", index=False)
            hourly.to_excel(writer, sheet_name="逐小时预报", index=False)
            daily.to_excel(writer, sheet_name="逐日预报", index=False)
            reasons.to_excel(writer, sheet_name="推荐依据", index=False)
            _style_excel(writer.book)
        return buffer.getvalue()

    def _pdf(self, data: dict[str, Any], meta: dict[str, Any]) -> bytes:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        buffer = io.BytesIO()
        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            title="天气与穿衣建议",
        )
        styles = getSampleStyleSheet()
        body = ParagraphStyle(
            "ChineseBody",
            parent=styles["BodyText"],
            fontName="STSong-Light",
            fontSize=10,
            leading=16,
            wordWrap="CJK",
        )
        heading = ParagraphStyle(
            "ChineseHeading",
            parent=body,
            fontSize=17,
            leading=23,
            textColor=colors.HexColor("#102A43"),
            spaceAfter=8,
        )
        city = data["city"]["name"]
        current = data["current"]
        recommendation = data.get("recommendation", {})
        story = [
            Paragraph(f"{escape(city)}天气与穿衣建议", heading),
            Paragraph(
                escape(
                    f"舒适度 {data.get('comfort', {}).get('score')} / 100，"
                    f"等级：{data.get('comfort', {}).get('level')}。"
                ),
                body,
            ),
            Spacer(1, 5 * mm),
        ]
        rows = [
            ["当前天气", escape(str(current.get("weather_condition", "未知")))],
            ["温度", f"{current.get('temperature_c', '暂无')} °C"],
            ["相对湿度", f"{current.get('relative_humidity_pct', '暂无')} %"],
            ["风速", f"{current.get('wind_speed_kmh', '暂无')} km/h"],
            ["保暖等级", escape(str(recommendation.get("thermal_label", "暂无")))],
        ]
        table = Table(rows, colWidths=[38 * mm, 125 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, -1), "STSong-Light"),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF4FF")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#102A43")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E5F0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.extend([table, Spacer(1, 6 * mm), Paragraph("穿衣建议", heading)])
        for label, values in recommendation.get("items", {}).items():
            story.append(
                Paragraph(
                    f"<b>{escape(label)}：</b>{escape('、'.join(values) or '暂无')}",
                    body,
                )
            )
        story.extend([Spacer(1, 4 * mm), Paragraph("推荐依据", heading)])
        for reason in recommendation.get("reasons", []):
            story.append(
                Paragraph(f"• {escape(str(reason.get('text', '')))}", body)
            )
        source = escape(str(meta.get("source", "Open-Meteo")))
        updated = escape(str(meta.get("updated_at", "")))
        mode = escape(str(meta.get("mode", "")))
        story.extend(
            [
                Spacer(1, 5 * mm),
                Paragraph(
                    f"数据来源：{source}；数据模式：{mode}；更新时间：{updated}。",
                    body,
                ),
                Paragraph(
                    "穿衣建议仅用于生活辅助，不替代医疗或安全建议。",
                    body,
                ),
            ]
        )
        document.build(story)
        return buffer.getvalue()


def _safe(value: Any) -> str:
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def _sanitize_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return frame
    result = frame.copy()
    for column in result.columns:
        result[column] = result[column].map(
            lambda value: _safe(value)
            if isinstance(value, str)
            else value
        )
    return result


def _style_excel(workbook) -> None:
    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1D4ED8")
        for column_cells in sheet.columns:
            width = min(
                max(len(str(cell.value or "")) for cell in column_cells) + 2,
                42,
            )
            sheet.column_dimensions[column_cells[0].column_letter].width = width

