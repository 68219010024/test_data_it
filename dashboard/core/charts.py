"""กราฟทุกใบของเว็บ: เส้น แท่ง แท่งนอน แท่งสะสม ตารางสี และเมทริกซ์ 4 ช่อง

กติกา: 1 กราฟตอบ 1 คำถาม ไม่มีแกนคู่ ไม่มีวงกลม ตัวเลขสำคัญเขียนบนกราฟ
"""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from .theme import current, plotly_layout

CONF = {"displayModeBar": False, "responsive": True}


def _fmt(v) -> str:
    """ป้ายตัวเลขบนกราฟ: จำนวนเต็มไม่ใส่ทศนิยม ค่าน้อยที่มีเศษจึงใส่ 2 ตำแหน่ง"""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "-"
    if abs(f) >= 100 or f.is_integer():
        return f"{f:,.0f}"
    return f"{f:,.2f}"


def show(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", config=CONF)


def line(x, y, ylab: str, name: str = "", dashed_points=None, height: int = 330,
         color: str | None = None, xlab: str = "ปี พ.ศ.") -> go.Figure:
    """กราฟเส้นพร้อมป้ายตัวเลขบนจุด จุดที่อยู่ใน dashed_points วาดเป็นวงกลมกลวง"""
    c = current()
    col = color or c["water"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=y, mode="lines+markers+text", name=name or ylab,
        line=dict(color=col, width=3),
        marker=dict(size=9, color=col),
        text=[_fmt(v) for v in y],
        textposition="top center", textfont=dict(size=11, color=c["muted"]),
        hovertemplate="ปี %{x}<br>%{y:,.0f}<extra></extra>"))
    if dashed_points:
        xs = [a for a in x if a in dashed_points]
        ys = [v for a, v in zip(x, y) if a in dashed_points]
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="markers", showlegend=False,
            marker=dict(size=15, color=c["page"], line=dict(color=col, width=3)),
            hovertemplate="ปี %{x}<br>%{y:,.0f}<br>ข้อมูลไม่ครบ<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, showlegend=False))
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    fig.update_xaxes(title_text=xlab, type="category")
    return fig


def bars(x, y, ylab: str, height: int = 330, hatch_x=None, color: str | None = None,
         text_fmt: str = "{:,.0f}", xlab: str = "ปี พ.ศ.") -> go.Figure:
    """แท่งแนวตั้ง แท่งที่อยู่ใน hatch_x วาดเป็นลายขีด (ข้อมูลเทียบข้ามปีไม่ได้)"""
    c = current()
    col = color or c["water"]
    hatch_x = set(hatch_x or [])
    fig = go.Figure(go.Bar(
        x=x, y=y, marker=dict(
            color=[c["page"] if a in hatch_x else col for a in x],
            line=dict(color=col, width=2),
            pattern=dict(shape=["/" if a in hatch_x else "" for a in x],
                         fgcolor=col, size=5, solidity=0.35)),
        text=[text_fmt.format(v) for v in y], textposition="outside",
        textfont=dict(size=11, color=c["muted"]),
        hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, showlegend=False))
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    fig.update_xaxes(title_text=xlab, type="category")
    return fig


def grouped_bars(x, series: dict, ylab: str, height: int = 360, hatch_x=None,
                 xlab: str = "ปี พ.ศ.") -> go.Figure:
    """แท่งหลายชุดต่อหมวด เช่น อัตราเดิม/อัตราใหม่"""
    c = current()
    colors = [c["water"], c["amber"], c["teal"]]
    hatch_x = set(hatch_x or [])
    fig = go.Figure()
    for i, (name, y) in enumerate(series.items()):
        col = colors[i % len(colors)]
        fig.add_trace(go.Bar(
            name=name, x=x, y=y,
            marker=dict(color=[c["page"] if a in hatch_x else col for a in x],
                        line=dict(color=col, width=2),
                        pattern=dict(shape=["/" if a in hatch_x else "" for a in x],
                                     fgcolor=col, size=5, solidity=0.35)),
            text=[f"{v:,.0f}" for v in y], textposition="outside",
            textfont=dict(size=10, color=c["muted"]),
            hovertemplate="%{x}<br>" + name + ": %{y:,.0f}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, barmode="group", showlegend=True))
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    fig.update_xaxes(title_text=xlab, type="category")
    return fig


def barh(labels, values, xlab: str, height: int | None = None, color: str | None = None,
         highlight=None) -> go.Figure:
    """แท่งนอนสำหรับจัดอันดับ ชื่อจังหวัดยาวอ่านง่ายกว่าแนวตั้ง"""
    c = current()
    col = color or c["water"]
    highlight = set(highlight or [])
    cols = [c["teal"] if l in highlight else col for l in labels]
    h = height or max(260, 30 * len(labels) + 70)
    fig = go.Figure(go.Bar(
        x=values[::-1], y=labels[::-1], orientation="h",
        marker=dict(color=cols[::-1]),
        text=[f"{v:,.0f}" for v in values[::-1]], textposition="outside",
        textfont=dict(size=11, color=c["muted"]),
        hovertemplate="%{y}<br>%{x:,.0f}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=h, showlegend=False,
                                      margin=dict(l=10, r=70, t=10, b=30)))
    fig.update_xaxes(title_text=xlab, rangemode="tozero")
    fig.update_yaxes(title_text="")
    return fig


def pareto(labels, share, cum_share, height: int = 380) -> go.Figure:
    """แท่ง % ของแต่ละจังหวัด + เส้น % สะสม ใช้แกนเดียวเพราะหน่วยเดียวกัน"""
    c = current()
    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=share, name="สัดส่วนของจังหวัดนั้น (%)",
                         marker=dict(color=c["water_soft"], line=dict(color=c["water"], width=1)),
                         hovertemplate="%{x}<br>%{y:.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=labels, y=cum_share, name="รวมสะสมตั้งแต่อันดับ 1 (%)",
                             mode="lines+markers", line=dict(color=c["deep2"], width=3),
                             marker=dict(size=7),
                             hovertemplate="%{x}<br>สะสม %{y:.1f}%<extra></extra>"))
    fig.add_hline(y=80, line_dash="dash", line_color=c["muted"],
                  annotation_text="80%", annotation_position="right")
    fig.update_layout(**plotly_layout(height=height, showlegend=True))
    fig.update_yaxes(title_text="สัดส่วนของผู้ได้รับผลกระทบทั้งประเทศ (%)", range=[0, 105])
    fig.update_xaxes(title_text="จังหวัด (เรียงจากมากไปน้อย)", tickangle=-55)
    return fig


def heat(matrix, x, y, zlab: str, height: int | None = None, text=None,
         hover: str = "%{y} ปี %{x}<br>%{z:,.0f}<extra></extra>") -> go.Figure:
    """ตารางสี เช่น จังหวัด x ปี ยิ่งเข้มยิ่งโดนหนัก"""
    c = current()
    scale = ([[0, c["page"]], [0.25, c["water_soft"]], [0.6, c["water"]], [1, c["deep"]]]
             if c["name"] == "light" else
             [[0, c["surface"]], [0.25, c["water_soft"]], [0.6, c["water"]], [1, "#BFE2FA"]])
    h = height or max(300, 22 * len(y) + 90)
    fig = go.Figure(go.Heatmap(
        z=matrix, x=x, y=y, colorscale=scale, hovertemplate=hover,
        colorbar=dict(title=dict(text=zlab, side="right", font=dict(color=c["text"])), thickness=12, len=0.8,
                      tickfont=dict(color=c["text"])),
        text=text, texttemplate="%{text}" if text is not None else None,
        textfont=dict(size=10)))
    fig.update_layout(**plotly_layout(height=h, margin=dict(l=10, r=10, t=10, b=30)))
    fig.update_xaxes(title_text="ปี พ.ศ.", type="category", side="top")
    fig.update_yaxes(title_text="", autorange="reversed")
    return fig


def matrix4(df, xcol: str, ycol: str, labelcol: str, groupcol: str,
            vline: float, hline: float, xlab: str, ylab: str,
            annotate_top: int = 8, height: int = 460) -> go.Figure:
    """เมทริกซ์ 4 ช่อง ความถี่ x ความรุนแรง"""
    c = current()
    gcolor = {
        "ซ้ำซากและรุนแรง": c["danger"],
        "ซ้ำซากแต่ความรุนแรงต่ำ": c["amber"],
        "นาน ๆ ครั้งแต่รุนแรง": c["water"],
        "ความเสี่ยงต่ำ": c["muted"],
    }
    fig = go.Figure()
    for g, sub in df.groupby(groupcol):
        fig.add_trace(go.Scatter(
            x=sub[xcol], y=sub[ycol], mode="markers", name=f"{g} ({len(sub)})",
            marker=dict(size=12, color=gcolor.get(g, c["water"]),
                        line=dict(color=c["surface"], width=1)),
            customdata=sub[[labelcol]],
            hovertemplate="%{customdata[0]}<br>" + xlab + ": %{x}<br>" + ylab + ": %{y:,.0f}<extra></extra>"))
    fig.add_vline(x=vline, line_dash="dash", line_color=c["muted"])
    fig.add_hline(y=hline, line_dash="dash", line_color=c["muted"])
    top = df.nlargest(annotate_top, ycol)
    for _, r in top.iterrows():
        fig.add_annotation(x=r[xcol], y=r[ycol], text=r[labelcol], showarrow=False,
                           yshift=13, font=dict(size=11, color=c["text"]))
    fig.update_layout(**plotly_layout(height=height, showlegend=True))
    fig.update_xaxes(title_text=xlab, dtick=1)
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    return fig


def scatter(x, y, xlab: str, ylab: str, height: int = 330, color: str | None = None,
            labels=None) -> go.Figure:
    c = current()
    fig = go.Figure(go.Scatter(
        x=x, y=y, mode="markers",
        marker=dict(size=9, color=color or c["water"], opacity=0.65),
        customdata=labels if labels is not None else None,
        hovertemplate=(("%{customdata}<br>" if labels is not None else "")
                       + xlab + ": %{x:,.0f}<br>" + ylab + ": %{y:,.0f}<extra></extra>")))
    fig.update_layout(**plotly_layout(height=height, showlegend=False))
    fig.update_xaxes(title_text=xlab, rangemode="tozero")
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    return fig


# ====================================================================== กราฟเพิ่มสำหรับเฟส B และ C
def stacked_bars(x, series: dict, ylab: str, height: int = 340, colors: list | None = None,
                 horizontal: bool = False, show_text: bool = True) -> go.Figure:
    """แท่งซ้อน เช่น ระดับความเสียหายรายปี"""
    c = current()
    colors = colors or [c["teal"], c["water"], c["danger"], c["muted"], c["amber"]]
    fig = go.Figure()
    for i, (name, y) in enumerate(series.items()):
        fig.add_trace(go.Bar(
            name=name, x=(y if horizontal else x), y=(x if horizontal else y),
            orientation="h" if horizontal else "v",
            marker=dict(color=colors[i % len(colors)], line=dict(color=c["surface"], width=1)),
            text=[(f"{v:,.0f}" if v else "") for v in y] if show_text else None,
            textposition="inside", insidetextanchor="middle",
            textfont=dict(size=12, color="#FFFFFF" if c["name"] == "light" else "#06192B"),
            hovertemplate="%{x}<br>" + name + ": %{y:,.0f}<extra></extra>" if not horizontal else
                          "%{y}<br>" + name + ": %{x:,.0f}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, barmode="stack", showlegend=True))
    if horizontal:
        fig.update_xaxes(title_text=ylab)
        fig.update_yaxes(title_text="", autorange="reversed")
    else:
        fig.update_yaxes(title_text=ylab, rangemode="tozero")
        fig.update_xaxes(title_text="ปี พ.ศ.", type="category")
    return fig


def multi_line(x, series: dict, ylab: str, height: int = 340, dashed_x=None,
               ref: dict | None = None, label_last: bool = True) -> go.Figure:
    """เส้นหลายชุด เช่น เทียบจังหวัด ref = เส้นอ้างอิง (เช่น ค่ากลางของทั้งประเทศ) วาดเป็นเส้นประสีจาง"""
    c = current()
    pal = [c["water"], c["danger"], c["teal"], c["amber"], c["violet"], c["deep2"]]
    dashed_x = set(dashed_x or [])
    fig = go.Figure()
    for i, (name, y) in enumerate(series.items()):
        col = pal[i % len(pal)]
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name=name,
                                 line=dict(color=col, width=3), marker=dict(size=8, color=col),
                                 hovertemplate=name + "<br>ปี %{x}: %{y:,.0f}<extra></extra>"))
        pts = [(a, v) for a, v in zip(x, y) if a in dashed_x]
        if pts:
            fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="markers",
                                     showlegend=False, hoverinfo="skip",
                                     marker=dict(size=13, color=c["page"], line=dict(color=col, width=3))))
    for name, y in (ref or {}).items():
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name=name,
                                 line=dict(color=c["muted"], width=2, dash="dash"),
                                 hovertemplate=name + "<br>ปี %{x}: %{y:,.0f}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, showlegend=True))
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    fig.update_xaxes(title_text="ปี พ.ศ.", type="category")
    return fig


def scatter_color(df, x: str, y: str, color: str, xlab: str, ylab: str, hover: str = "province",
                  height: int = 380, trend: bool = True) -> go.Figure:
    """จุดกระจาย แยกสีตามกลุ่ม (เช่น ปี) พร้อมเส้นแนวโน้มรวมถ้าต้องการ"""
    import numpy as np
    c = current()
    pal = [c["water"], c["teal"], c["amber"], c["violet"], c["danger"], c["deep2"], c["muted"]]
    fig = go.Figure()
    for i, (k, sub) in enumerate(df.groupby(color)):
        fig.add_trace(go.Scatter(
            x=sub[x], y=sub[y], mode="markers", name=str(k),
            marker=dict(size=9, color=pal[i % len(pal)], opacity=0.7, line=dict(color=c["surface"], width=0.5)),
            customdata=sub[[hover]],
            hovertemplate="%{customdata[0]}<br>" + xlab + ": %{x:,.0f}<br>" + ylab + ": %{y:,.0f}<extra>" + str(k) + "</extra>"))
    d = df.dropna(subset=[x, y])
    if trend and len(d) > 2 and d[x].nunique() > 1:
        k, b = np.polyfit(d[x], d[y], 1)
        xs = np.array([d[x].min(), d[x].max()])
        fig.add_trace(go.Scatter(x=xs, y=k * xs + b, mode="lines", name="เส้นแนวโน้มรวม",
                                 line=dict(color=c["text"], width=2, dash="dot"), hoverinfo="skip"))
    fig.update_layout(**plotly_layout(height=height, showlegend=True))
    fig.update_xaxes(title_text=xlab, rangemode="tozero")
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    return fig


def bubble_map(df, value_col: str, vlabel: str, group_col: str | None = None,
               height: int = 700, size_max: float = 52, label_top: int = 10,
               extra_cols: list | None = None) -> go.Figure:
    """แผนที่วงกลม: ขนาดวงกลมเป็นสัดส่วนกับพื้นที่ตามค่า ตำแหน่งคือตัวเมืองจังหวัดโดยประมาณ (core/geo.py)
    ข้อมูลของกรมไม่มีพิกัด ตำแหน่งทีมใส่เอง ต้องแสดงป้าย geo.GEO_LABEL ใกล้แผนที่เสมอ"""
    import numpy as np
    from . import geo
    c = current()
    d = df[df["province"].isin(geo.PROV_COORD)].copy()
    d["lat"] = d["province"].map(lambda p: geo.PROV_COORD[p][0])
    d["lon"] = d["province"].map(lambda p: geo.PROV_COORD[p][1])
    vmax = float(d[value_col].max()) if len(d) and d[value_col].max() > 0 else 1.0
    d["_size"] = 5 + (size_max - 5) * np.sqrt(d[value_col].clip(lower=0).fillna(0) / vmax)
    top = set(d.nlargest(label_top, value_col)["province"])
    d["_text"] = d["province"].where(d["province"].isin(top), "")
    gcolor = {"ซ้ำซากและรุนแรง": c["danger"], "ซ้ำซากแต่ความรุนแรงต่ำ": c["amber"],
              "นาน ๆ ครั้งแต่รุนแรง": c["water"], "ความเสี่ยงต่ำ": c["muted"],
              "เหนือ": c["water"], "กลาง": c["amber"], "ตะวันออก": c["teal"],
              "ตะวันออกเฉียงเหนือ": c["violet"], "ใต้": c["danger"]}
    fig = go.Figure()
    extra_cols = extra_cols or []
    groups = [(None, d)] if group_col is None else list(d.groupby(group_col))
    for k, sub in groups:
        col = gcolor.get(k, c["water"]) if k is not None else c["water"]
        cd = sub[["province", value_col] + extra_cols]
        ht = "%{customdata[0]}<br>" + vlabel + ": %{customdata[1]:,.0f}"
        for j, ec in enumerate(extra_cols, 2):
            ht += f"<br>{ec}: " + "%{customdata[" + str(j) + "]}"
        fig.add_trace(go.Scattergeo(
            lat=sub["lat"], lon=sub["lon"], mode="markers+text", name=(str(k) + f" ({len(sub)})") if k is not None else vlabel,
            marker=dict(size=sub["_size"], color=col, opacity=0.72, line=dict(color=c["surface"], width=1.2)),
            text=sub["_text"], textposition="top center", textfont=dict(size=13, color=c["text"]),
            customdata=cd.values, hovertemplate=ht + "<extra></extra>"))
    geo_frame(fig)
    fig.update_layout(**plotly_layout(height=height, showlegend=group_col is not None,
                                      margin=dict(l=0, r=0, t=0, b=0)))
    return fig


def geo_frame(fig: go.Figure, dark_panel: bool = False, labels: bool = True) -> go.Figure:
    """กรอบแผนที่ที่ใช้ร่วมกัน: เห็นทั้งประเทศรวมภาคใต้ เต็มความกว้าง มีชื่อประเทศเพื่อนบ้านและทะเล
    dark_panel=True ใช้พื้นแผนที่สีเข้มเสมอ (แผงแผนที่ความเสี่ยงหน้าแรก)
    ชั้นพื้นประเทศไทยถูกใส่เป็นชั้นแรก (ล่างสุด) ชั้นเดิมของ fig จึงเลื่อนไป 1 ตำแหน่ง"""
    from . import geo
    c = current()
    if dark_panel:
        land, ocean, line, other, lab = "#16324D", "#0A1E33", "#5F86A8", "#0F2740", "#9FBAD2"
    else:
        land, ocean, line, other, lab = c["surface2"], c["water_soft"], c["muted"], c["surface"], c["muted"]
    fig.update_geos(
        projection_type="mercator", fitbounds="locations",   # ย่อ/ขยายให้เห็นทั้งประเทศไทยพอดีกรอบเสมอ
        resolution=50, showcountries=True, countrycolor=line, countrywidth=1.2, showcoastlines=True,
        coastlinecolor=line, showland=True, landcolor=other, showocean=True, oceancolor=ocean,
        showlakes=False, showframe=False, bgcolor="rgba(0,0,0,0)")
    # ระบายพื้นประเทศไทยให้เด่นกว่าเพื่อนบ้าน (ใช้ขอบประเทศในตัวของ Plotly ไม่ต้องโหลดไฟล์เพิ่ม)
    fig.add_trace(go.Choropleth(locations=["THA"], z=[1], locationmode="ISO-3",
                                colorscale=[[0, land], [1, land]], showscale=False,
                                marker_line_color=line, marker_line_width=1.6, hoverinfo="skip"))
    fig.data = (fig.data[-1],) + tuple(fig.data[:-1])
    if labels:
        for name, la, lo, kind in geo.MAP_LABELS:
            fig.add_trace(go.Scattergeo(
                lat=[la], lon=[lo], mode="text", text=[name], showlegend=False, hoverinfo="skip",
                textfont=dict(size=15 if kind == "country" else 14, color=lab,
                              family="IBM Plex Sans Thai, sans-serif")))
    return fig


# ระดับความเสี่ยงของแต่ละจังหวัดในปีนั้น (เส้นแบ่งเป็นเกณฑ์ที่ทีมตั้งเอง ตรงกับหน้า "ระดับความเสียหาย")
RISK_LEVELS = [
    ("สูง: เกิน 100,000 คน", "#E5484D"),
    ("ปานกลาง: 10,000-100,000 คน", "#F08C2E"),
    ("ต่ำ: น้อยกว่า 10,000 คน", "#F5C542"),
    ("มีบันทึกแต่ไม่มีตัวเลข (ว่าง)", "#8FA3B5"),
    ("ไม่มีบันทึกในปีนั้น", "#3B5168"),
]


def _risk_level(v, has_row: bool) -> int:
    if not has_row:
        return 4
    if v != v:          # NaN = ว่าง ไม่ใช่ 0
        return 3
    return 0 if v > 100_000 else 1 if v >= 10_000 else 2


def risk_map(master, height: int = 760, warn_top: int = 6) -> go.Figure:
    """แผนที่ความเสี่ยงรายจังหวัด เล่นย้อนหลัง 7 ปี (ปุ่มเล่น/หยุด + แถบเลื่อนปี)
    จุด = ตัวเมืองจังหวัดโดยประมาณ สีตามระดับผู้ได้รับผลกระทบของปีนั้น ⚠ = จังหวัดที่หนักที่สุดของปีนั้น
    เฟรม "รวม 7 ปี": สีตามจำนวนปีที่ท่วมหนัก (สูง = 3 ปีขึ้นไป, ปานกลาง = 1-2 ปี, ต่ำ = ไม่เคยเกิน 100,000)"""
    import numpy as np
    from . import geo
    provs = [p for p in sorted(master["province"].unique()) if p in geo.PROV_COORD]
    lat = {p: geo.PROV_COORD[p][0] for p in provs}
    lon = {p: geo.PROV_COORD[p][1] for p in provs}
    years = sorted(int(y) for y in master["year"].unique())

    def frame_traces(key):
        if key == "all":
            cum = master.groupby("province")["people"].sum(min_count=1)
            heavy = master[master["people"] > 100_000].groupby("province").size()
            lv, val, note = {}, {}, {}
            for p in provs:
                h = int(heavy.get(p, 0))
                v = cum.get(p, np.nan)
                lv[p] = 0 if h >= 3 else 1 if h >= 1 else (2 if v == v else 3)
                val[p] = v
                note[p] = f"ท่วมหนัก (เกิน 100,000 คน) {h} จาก {len(years)} ปี · ยอดสะสม 7 ปี"
        else:
            g = master[master["year"] == key].set_index("province")
            lv = {p: _risk_level(g["people"].get(p, np.nan), p in g.index) for p in provs}
            val = {p: g["people"].get(p, np.nan) for p in provs}
            note = {p: f"ปี {key}: " + RISK_LEVELS[lv[p]][0] for p in provs}
        out = []
        for i, (lab, col) in enumerate(RISK_LEVELS):
            ps = [p for p in provs if lv[p] == i]
            out.append(go.Scattergeo(
                lat=[lat[p] for p in ps], lon=[lon[p] for p in ps], mode="markers", name=lab,
                marker=dict(size=14 if i < 3 else 9, color=col, opacity=0.95 if i < 3 else 0.75,
                            line=dict(color="#0A1E33", width=1)),
                customdata=[[p, ("ว่าง" if val[p] != val[p] else f"{val[p]:,.0f}"), note[p]] for p in ps],
                hovertemplate="<b>%{customdata[0]}</b><br>ผู้ได้รับผลกระทบ: %{customdata[1]} คน"
                              "<br>%{customdata[2]}<extra></extra>"))
        top = sorted([p for p in provs if val[p] == val[p]], key=lambda p: -val[p])[:warn_top]
        out.append(go.Scattergeo(
            lat=[lat[p] + 0.36 for p in top], lon=[lon[p] for p in top], mode="text", text=["⚠"] * len(top),
            textfont=dict(size=21, color="#FFD166"), name=f"⚠ {warn_top} จังหวัดที่หนักสุดในช่วงนั้น",
            showlegend=True, hoverinfo="skip"))
        out.append(go.Scattergeo(
            lat=[lat[p] - 0.42 for p in top[:3]], lon=[lon[p] for p in top[:3]], mode="text",
            text=top[:3], textfont=dict(size=13, color="#FFFFFF"), showlegend=False, hoverinfo="skip"))
        return out

    keys = ["all"] + years
    names = ["รวม 7 ปี"] + [str(y) for y in years]
    fig = go.Figure(data=frame_traces("all"))
    n_dyn = len(fig.data)
    geo_frame(fig, dark_panel=True)            # ชั้นข้อมูลเลื่อนไปอยู่ตำแหน่ง 1..n_dyn
    bkk = geo.PROV_COORD.get("กรุงเทพมหานคร")
    if bkk:
        fig.add_trace(go.Scattergeo(
            lat=[bkk[0]], lon=[bkk[1]], mode="markers+text", text=["  กรุงเทพฯ"], textposition="middle right",
            showlegend=False, hoverinfo="skip", textfont=dict(size=13, color="#FFFFFF"),
            marker=dict(size=11, color="rgba(0,0,0,0)", line=dict(color="#FFFFFF", width=2.5))))
    dyn_idx = list(range(1, n_dyn + 1))
    fig.frames = [go.Frame(data=frame_traces(k), traces=dyn_idx, name=nm) for k, nm in zip(keys, names)]
    steps = [dict(method="animate", label=nm,
                  args=[[nm], dict(mode="immediate", frame=dict(duration=900, redraw=True),
                                   transition=dict(duration=300))]) for nm in names]
    fig.update_layout(**plotly_layout(
        height=height, margin=dict(l=0, r=0, t=0, b=96), showlegend=True,
        font=dict(family="IBM Plex Sans Thai, Noto Sans Thai, sans-serif", size=14, color="#E9F2FA"),
        legend=dict(orientation="v", x=0.995, xanchor="right", y=0.98, yanchor="top",
                    bgcolor="rgba(8,24,42,0.85)", bordercolor="#2E4A66", borderwidth=1,
                    font=dict(color="#E9F2FA", size=13),
                    title=dict(text="ระดับความเสี่ยง", font=dict(color="#E9F2FA", size=14)))))
    fig.update_layout(
        paper_bgcolor="#071628",
        updatemenus=[dict(type="buttons", direction="left", x=0.01, y=-0.02, xanchor="left", yanchor="top",
                          pad=dict(r=8, t=8), bgcolor="#1B74B0", bordercolor="#4FA6DC",
                          font=dict(color="#FFFFFF", size=14), showactive=False,
                          buttons=[dict(label="▶ เล่นย้อนหลัง 7 ปี", method="animate",
                                        args=[None, dict(frame=dict(duration=1300, redraw=True), fromcurrent=True,
                                                         transition=dict(duration=350))]),
                                   dict(label="❚❚ หยุด", method="animate",
                                        args=[[None], dict(mode="immediate", frame=dict(duration=0, redraw=False))])])],
        sliders=[dict(active=0, x=0.25, len=0.73, y=-0.005, yanchor="top", pad=dict(t=0, b=6),
                      bgcolor="#4FA6DC", activebgcolor="#BFE2FA", bordercolor="#2E4A66",
                      font=dict(color="#E9F2FA", size=13), tickcolor="#9FBAD2",
                      currentvalue=dict(prefix="ช่วงข้อมูล: ", font=dict(color="#FFFFFF", size=15)),
                      steps=steps)])
    return fig
