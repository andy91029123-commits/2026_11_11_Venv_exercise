"""廣告投放與銷售額分析 Streamlit 應用程式。"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ml_model import (  # pyright: ignore[reportImplicitRelativeImport]
    DEFAULT_CSV_PATH,
    FEATURE_COLUMNS,
    INFLUENCER_COLUMN,
    INFLUENCER_ORDER,
    TARGET_COLUMN,
    ModelResult,
    compute_overview_stats,
    load_sales_data,
    predict_sales,
    train_sales_model,
)

st.set_page_config(
    page_title="廣告投放與銷售額分析",
    page_icon=":material/analytics:",
    layout="wide",
)


@st.cache_data(ttl=3600)
def get_sales_data() -> pd.DataFrame:
    """快取讀取 advSale.csv 資料。"""
    return load_sales_data(DEFAULT_CSV_PATH)


@st.cache_data(ttl=3600)
def get_overview_stats(df: pd.DataFrame) -> dict[str, Any]:
    """快取計算總覽統計資訊。"""
    return compute_overview_stats(df)


@st.cache_resource
def get_trained_model(df: pd.DataFrame) -> ModelResult:
    """快取訓練完成的線性迴歸模型。"""
    return train_sales_model(df)


def _format_effect(coef: float) -> str:
    """將迴歸係數格式化為易讀的影響力說明。"""
    if abs(coef) < 0.05:
        return "幾乎無影響"
    sign = "+" if coef >= 0 else ""
    return f"銷售額 {sign}{coef:.2f}"


def _build_horizontal_bar_chart(
    data: pd.DataFrame,
    x_col: str,
    y_col: str,
    y_sort: list[str],
    bar_color: str,
    value_format: str,
    x_domain: list[float] | None = None,
) -> alt.FacetChart | alt.LayerChart:
    """建立帶有數值標籤的水平長條圖。"""
    x_scale = alt.Scale(domain=x_domain) if x_domain else alt.Scale(zero=True)
    base = alt.Chart(data).encode(
        y=alt.Y(
            f"{y_col}:N",
            sort=y_sort,
            title=None,
            axis=alt.Axis(labelFontSize=13, labelPadding=8, ticks=False, domain=False),
        ),
        x=alt.X(f"{x_col}:Q", title=None, axis=None, scale=x_scale),
        tooltip=[
            alt.Tooltip(f"{y_col}:N", title=y_col),
            alt.Tooltip(f"{x_col}:Q", title=x_col, format=value_format),
        ],
    )

    bars = base.mark_bar(
        color=bar_color,
        cornerRadiusEnd=6,
        height=20,
    )
    labels = base.mark_text(
        align="left",
        baseline="middle",
        dx=6,
        fontSize=13,
        fontWeight="bold",
        color="#1f2937",
    ).encode(text=alt.Text(f"{x_col}:Q", format=value_format))

    return (
        (bars + labels)
        .properties(height=max(160, len(data) * 44), padding={"right": 48})
        .configure_view(strokeWidth=0)
    )


def render_overview(
    df: pd.DataFrame, stats: dict[str, Any], model_result: ModelResult
) -> None:
    """渲染「總覽」頁面，版面對齊草圖設計。"""
    kpis = stats["kpis"]

    # 第一排：4 個 KPI 卡片
    kpi_configs = [
        ("平均銷售額", TARGET_COLUMN, ".1f"),
        ("電視廣告平均投入", "電視廣告", ".1f"),
        ("廣播廣告平均投入", "廣播廣告", ".1f"),
        ("社群媒體平均投入", "社群媒體廣告", ".1f"),
    ]
    kpi_cols = st.columns(4, gap="medium")
    for col, (label, key, fmt) in zip(kpi_cols, kpi_configs, strict=True):
        info = kpis[key]
        with col:
            with st.container(border=True):
                st.metric(
                    label=label,
                    value=f"{info['mean']:{fmt}}",
                )
                st.caption(f"範圍 {info['min']:.1f} – {info['max']:.1f}")

    # 第二排：相關性與網紅廣告級距圖表
    chart_left, chart_right = st.columns(2, gap="medium")

    with chart_left:
        with st.container(border=True, height="stretch"):
            st.subheader("各通路與銷售額的相關性")
            st.caption("相關係數越接近 1，代表投入與銷售額越同步")
            corr_chart = _build_horizontal_bar_chart(
                data=stats["correlations"],
                x_col="相關係數",
                y_col="通路",
                y_sort=FEATURE_COLUMNS,
                bar_color="#165bd4",
                value_format=".3f",
                x_domain=[0.0, 1.15],
            )
            st.altair_chart(
                corr_chart,
                width="stretch",
                alt="各廣告通路與銷售額的相關係數長條圖，電視廣告最高達 0.999",
            )
            st.caption(
                "電視與銷售額幾乎線性連動；廣播與社群的相關性，多半來自它們與電視預算一起變動。"
            )

    with chart_right:
        with st.container(border=True, height="stretch"):
            st.subheader("網紅廣告級距：平均銷售額")
            sample_avg = stats["total_rows"] // len(INFLUENCER_ORDER)
            st.caption(f"四個級距的樣本數相近（約 {sample_avg:,} 筆）")
            influencer_chart = _build_horizontal_bar_chart(
                data=stats["influencer_stats"],
                x_col="平均銷售額",
                y_col=INFLUENCER_COLUMN,
                y_sort=INFLUENCER_ORDER,
                bar_color="#b44c0a",
                value_format=".1f",
                x_domain=[0.0, 230.0],
            )
            st.altair_chart(
                influencer_chart,
                width="stretch",
                alt="四個網紅廣告級距的平均銷售額長條圖，各級距均值介於 190.5 至 196.7",
            )
            st.caption("各級距差距很小，網紅規模與銷售額之間看不出明顯關係。")

    # 第三排：預算模擬與模型摘要
    bottom_left, bottom_right = st.columns(2, gap="medium")

    with bottom_left:
        with st.container(border=True, height="stretch"):
            st.subheader("預算模擬")
            st.caption("輸入各通路投入，估算銷售額")

            with st.form("budget_simulation_form", border=False):
                in_col1, in_col2, in_col3 = st.columns(3, gap="small")
                with in_col1:
                    tv_budget = st.number_input(
                        "電視廣告",
                        min_value=0.0,
                        max_value=500.0,
                        value=54.0,
                        step=1.0,
                    )
                with in_col2:
                    radio_budget = st.number_input(
                        "廣播廣告",
                        min_value=0.0,
                        max_value=500.0,
                        value=18.0,
                        step=1.0,
                    )
                with in_col3:
                    social_budget = st.number_input(
                        "社群媒體廣告",
                        min_value=0.0,
                        max_value=500.0,
                        value=3.0,
                        step=1.0,
                    )

                estimated_sales = predict_sales(
                    model_result.model, tv_budget, radio_budget, social_budget
                )
                with st.container(border=True):
                    res_label_col, res_val_col = st.columns(
                        [1, 1], vertical_alignment="center"
                    )
                    with res_label_col:
                        st.markdown("**估計銷售額**")
                    with res_val_col:
                        st.metric(
                            label="估計銷售額數值",
                            value=f"{estimated_sales:.1f}",
                            label_visibility="collapsed",
                        )

                st.form_submit_button(
                    "重新計算",
                    type="primary",
                    width="stretch",
                    icon=":material/calculate:",
                )

    with bottom_right:
        with st.container(border=True, height="stretch"):
            st.subheader("模型摘要")
            st.caption("以三個數值通路做線性迴歸")

            summary_rows = [
                ("解釋力 R²", f"{model_result.r2_full * 100:.1f}%"),
                (
                    "電視每增加 1 單位",
                    _format_effect(model_result.coefficients["電視廣告"]),
                ),
                (
                    "廣播每增加 1 單位",
                    _format_effect(model_result.coefficients["廣播廣告"]),
                ),
                (
                    "社群每增加 1 單位",
                    _format_effect(model_result.coefficients["社群媒體廣告"]),
                ),
            ]
            for metric_name, metric_val in summary_rows:
                row_left, row_right = st.columns([3, 2])
                with row_left:
                    st.write(metric_name)
                with row_right:
                    st.markdown(f"**{metric_val}**")
                st.divider()

            st.caption(
                f"測試集驗證：R² = {model_result.r2_test:.4f} · "
                f"RMSE = {model_result.rmse_test:.2f} · MAE = {model_result.mae_test:.2f}"
            )
            st.caption(
                "在這份資料中，電視投入幾乎決定了銷售額；預算若要取捨，可先檢視廣播與社群的實際成效。"
            )


def render_channel_comparison(df: pd.DataFrame) -> None:
    """渲染「通路比較」頁面。"""
    col_scatter, col_corr = st.columns([3, 2], gap="medium")

    with col_scatter:
        with st.container(border=True, height="stretch"):
            st.subheader("各通路投入與銷售額關係")
            selected_channel = st.segmented_control(
                "選擇廣告通路",
                options=FEATURE_COLUMNS,
                default=FEATURE_COLUMNS[0],
                key="channel_scatter_select",
            )
            channel = selected_channel or FEATURE_COLUMNS[0]

            sample_df = df.sample(n=min(1000, len(df)), random_state=42)
            points = (
                alt.Chart(sample_df)
                .mark_circle(size=36, opacity=0.45, color="#165bd4")
                .encode(
                    x=alt.X(f"{channel}:Q", title=f"{channel}投入"),
                    y=alt.Y(f"{TARGET_COLUMN}:Q", title=TARGET_COLUMN),
                    tooltip=[
                        alt.Tooltip(f"{channel}:Q", format=".2f"),
                        alt.Tooltip(f"{TARGET_COLUMN}:Q", format=".2f"),
                        alt.Tooltip(f"{INFLUENCER_COLUMN}:N"),
                    ],
                )
            )
            trend_line = points.transform_regression(
                channel, TARGET_COLUMN
            ).mark_line(color="#b44c0a", strokeWidth=2.5)

            st.altair_chart(
                (points + trend_line).properties(height=340),
                width="stretch",
                alt=f"{channel}與銷售額散佈圖及迴歸趨勢線",
            )

    with col_corr:
        with st.container(border=True, height="stretch"):
            st.subheader("通路間相關係數矩陣")
            st.caption("廣播與電視高度正相關，解釋為何單變量看廣播也有高相關性")
            cols = FEATURE_COLUMNS + [TARGET_COLUMN]
            corr_values = np.corrcoef(df[cols].to_numpy(dtype=float), rowvar=False)
            corr_matrix = (
                pd.DataFrame(corr_values, index=pd.Index(cols), columns=pd.Index(cols))
                .reset_index()
                .melt(id_vars="index", var_name="欄位B", value_name="相關係數")
                .rename(columns={"index": "欄位A"})
            )
            heatmap = (
                alt.Chart(corr_matrix)
                .mark_rect()
                .encode(
                    x=alt.X("欄位A:N", title=None, sort=FEATURE_COLUMNS + [TARGET_COLUMN]),
                    y=alt.Y("欄位B:N", title=None, sort=FEATURE_COLUMNS + [TARGET_COLUMN]),
                    color=alt.Color(
                        "相關係數:Q",
                        scale=alt.Scale(scheme="blues", domain=[0, 1]),
                        legend=None,
                    ),
                    tooltip=[
                        "欄位A:N",
                        "欄位B:N",
                        alt.Tooltip("相關係數:Q", format=".3f"),
                    ],
                )
            )
            text = heatmap.mark_text(fontSize=12, fontWeight="bold").encode(
                text=alt.Text("相關係數:Q", format=".2f"),
                color=alt.condition(
                    alt.datum["相關係數"] > 0.7,
                    alt.value("white"),
                    alt.value("#1f2937"),
                ),
            )
            st.altair_chart(
                (heatmap + text).properties(height=340),
                width="stretch",
                alt="廣告通路與銷售額相關係數熱力圖",
            )

    with st.container(border=True):
        st.subheader("網紅廣告各級距銷售額分佈")
        boxplot = (
            alt.Chart(df)
            .mark_boxplot(extent="min-max", size=40, color="#b44c0a")
            .encode(
                x=alt.X(f"{INFLUENCER_COLUMN}:N", sort=INFLUENCER_ORDER, title="網紅級距"),
                y=alt.Y(f"{TARGET_COLUMN}:Q", title=TARGET_COLUMN),
            )
            .properties(height=280)
        )
        st.altair_chart(
            boxplot,
            width="stretch",
            alt="網紅廣告四個級距的銷售額箱型分佈圖",
        )


def render_raw_data(df: pd.DataFrame) -> None:
    """渲染「原始資料」頁面。"""
    with st.container(border=True):
        st.subheader("資料篩選與探索")
        filter_col1, filter_col2 = st.columns([2, 3], gap="medium")
        with filter_col1:
            selected_levels = st.pills(
                "網紅廣告級距",
                options=INFLUENCER_ORDER,
                selection_mode="multi",
                default=INFLUENCER_ORDER,
            )
        with filter_col2:
            sale_values = df[TARGET_COLUMN].to_numpy(dtype=float)
            min_sale = float(np.min(sale_values))
            max_sale = float(np.max(sale_values))
            sale_range = st.slider(
                "銷售額區間",
                min_value=min_sale,
                max_value=max_sale,
                value=(min_sale, max_sale),
            )

        levels = selected_levels if selected_levels else INFLUENCER_ORDER
        filtered_df = df[
            df[INFLUENCER_COLUMN].isin(levels)
            & df[TARGET_COLUMN].between(sale_range[0], sale_range[1])
        ]

        info_col, dl_col = st.columns([3, 1], vertical_alignment="center")
        with info_col:
            st.caption(f"目前顯示 {len(filtered_df):,} / {len(df):,} 筆紀錄")
        with dl_col:
            csv_bytes = filtered_df.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="下載篩選結果 CSV",
                data=csv_bytes,
                file_name="advSale_filtered.csv",
                mime="text/csv",
                width="stretch",
                icon=":material/download:",
            )

        st.dataframe(
            filtered_df,
            width="stretch",
            height=400,
            alt="篩選後的廣告投放與銷售額原始資料表",
        )

    with st.container(border=True):
        st.subheader("數值欄位敘述統計")
        st.dataframe(
            filtered_df.describe().round(2),
            width="stretch",
            alt="篩選後資料集的數值欄位敘述統計表",
        )


def main() -> None:
    """應用程式主進入點。"""
    df = get_sales_data()
    stats = get_overview_stats(df)
    model_result = get_trained_model(df)

    # 頂部標題與頁面切換列
    header_left, header_right = st.columns([3, 2], vertical_alignment="center")
    with header_left:
        st.title("廣告投放與銷售額分析")
        missing_text = (
            "無缺漏值" if stats["missing_count"] == 0 else f"缺漏值 {stats['missing_count']} 筆"
        )
        st.caption(
            f"資料來源: advSale.csv · 共 {stats['total_rows']:,} 筆投放紀錄 · {missing_text}"
        )
    with header_right:
        _, nav_align = st.columns([1, 2])
        with nav_align:
            active_tab = st.segmented_control(
                "頁面導覽",
                options=["總覽", "通路比較", "原始資料"],
                default="總覽",
                label_visibility="collapsed",
                width="stretch",
                key="main_navigation",
            )

    current_view = active_tab or "總覽"
    if current_view == "總覽":
        render_overview(df, stats, model_result)
    elif current_view == "通路比較":
        render_channel_comparison(df)
    else:
        render_raw_data(df)


main()
