import pandas as pd
import plotly.graph_objects as go
import streamlit as st

SCENARIOS = {
    "NHS 4-Year (Slipping & Over Budget)": {
        "total_q": 16,
        "current_q": 6,
        "note": (
            "Illustrative Q6 snapshot of the £185k ringfenced delivery budget "
            "(Apprenticeship Levy excluded from cash AC). Models a subcontractor "
            "dropout delaying Level 3 apprenticeships and priority-cohort intake."
        ),
        "rows": [
            {
                "Metric ID": "SV-1A-JOBS",
                "Deliverable": "Permanent technician roles",
                "Unit": "roles",
                "Budget (£)": 42000,
                "Target": 8.0,
                "Actual": 7.0,
                "Actual Cost (£)": 41000,
                "Start Q": 1,
                "Due Q": 2,
            },
            {
                "Metric ID": "SV-1BC-PAY",
                "Deliverable": "RLW & Tier-2 payroll audit cycles",
                "Unit": "audits",
                "Budget (£)": 20000,
                "Target": 4.0,
                "Actual": 1.5,
                "Actual Cost (£)": 7800,
                "Start Q": 1,
                "Due Q": 16,
            },
            {
                "Metric ID": "SV-2AB-SKILLS",
                "Deliverable": "Level 3 apprenticeships (City & Guilds)",
                "Unit": "apprentices",
                "Budget (£)": 35000,
                "Target": 5.0,
                "Actual": 1.0,
                "Actual Cost (£)": 13500,
                "Start Q": 2,
                "Due Q": 12,
            },
            {
                "Metric ID": "SV-2C-COHORT",
                "Deliverable": "Priority-cohort placements (NEET/care/disab.)",
                "Unit": "placements",
                "Budget (£)": 28000,
                "Target": 7.0,
                "Actual": 4.0,
                "Actual Cost (£)": 19500,
                "Start Q": 1,
                "Due Q": 8,
            },
            {
                "Metric ID": "OPS-ERP",
                "Deliverable": "SAP S/4HANA API & validation cutover",
                "Unit": "% complete",
                "Budget (£)": 22000,
                "Target": 100.0,
                "Actual": 95.0,
                "Actual Cost (£)": 25500,
                "Start Q": 1,
                "Due Q2_PLACEHOLDER": 0,
                "Due Q": 2,
            },
            {
                "Metric ID": "SME-PILOT",
                "Deliverable": "Tier-2 SME onboarding & 90-day pilot",
                "Unit": "SMEs",
                "Budget (£)": 20000,
                "Target": 12.0,
                "Actual": 10.0,
                "Actual Cost (£)": 18200,
                "Start Q": 1,
                "Due Q": 4,
            },
            {
                "Metric ID": "PA23-S71",
                "Deliverable": "PA23 s.71 annual assured KPI reports",
                "Unit": "reports",
                "Budget (£)": 18000,
                "Target": 4.0,
                "Actual": 1.5,
                "Actual Cost (£)": 6500,
                "Start Q": 1,
                "Due Q": 16,
            },
        ],
    },
    "NHS 4-Year (On Track)": {
        "total_q": 16,
        "current_q": 6,
        "note": (
            "Illustrative Q6 snapshot of the £185k ringfenced delivery budget "
            "tracking near baseline schedule and cost efficiency."
        ),
        "rows": [
            {
                "Metric ID": "SV-1A-JOBS",
                "Deliverable": "Permanent technician roles",
                "Unit": "roles",
                "Budget (£)": 42000,
                "Target": 8.0,
                "Actual": 8.0,
                "Actual Cost (£)": 41200,
                "Start Q": 1,
                "Due Q": 2,
            },
            {
                "Metric ID": "SV-1BC-PAY",
                "Deliverable": "RLW & Tier-2 payroll audit cycles",
                "Unit": "audits",
                "Budget (£)": 20000,
                "Target": 4.0,
                "Actual": 1.5,
                "Actual Cost (£)": 7400,
                "Start Q": 1,
                "Due Q": 16,
            },
            {
                "Metric ID": "SV-2AB-SKILLS",
                "Deliverable": "Level 3 apprenticeships (City & Guilds)",
                "Unit": "apprentices",
                "Budget (£)": 35000,
                "Target": 5.0,
                "Actual": 2.3,
                "Actual Cost (£)": 15800,
                "Start Q": 2,
                "Due Q": 12,
            },
            {
                "Metric ID": "SV-2C-COHORT",
                "Deliverable": "Priority-cohort placements (NEET/care/disab.)",
                "Unit": "placements",
                "Budget (£)": 28000,
                "Target": 7.0,
                "Actual": 5.2,
                "Actual Cost (£)": 20600,
                "Start Q": 1,
                "Due Q": 8,
            },
            {
                "Metric ID": "OPS-ERP",
                "Deliverable": "SAP S/4HANA API & validation cutover",
                "Unit": "% complete",
                "Budget (£)": 22000,
                "Target": 100.0,
                "Actual": 100.0,
                "Actual Cost (£)": 21800,
                "Start Q": 1,
                "Due Q": 2,
            },
            {
                "Metric ID": "SME-PILOT",
                "Deliverable": "Tier-2 SME onboarding & 90-day pilot",
                "Unit": "SMEs",
                "Budget (£)": 20000,
                "Target": 12.0,
                "Actual": 12.0,
                "Actual Cost (£)": 19700,
                "Start Q": 1,
                "Due Q": 4,
            },
            {
                "Metric ID": "PA23-S71",
                "Deliverable": "PA23 s.71 annual assured KPI reports",
                "Unit": "reports",
                "Budget (£)": 18000,
                "Target": 4.0,
                "Actual": 1.5,
                "Actual Cost (£)": 6700,
                "Start Q": 1,
                "Due Q": 16,
            },
        ],
    },
    "Engineering 3-Year (£90k Baseline)": {
        "total_q": 12,
        "current_q": 4,
        "note": (
            "Illustrative Q4 snapshot mapped to the 3-year engineering sample "
            "(6 local roles, 4 apprenticeships, 18 Tier-2 SMEs) with an assumed £90k delivery budget."
        ),
        "rows": [
            {
                "Metric ID": "SV-1A-JOBS",
                "Deliverable": "Permanent local roles",
                "Unit": "roles",
                "Budget (£)": 24000,
                "Target": 6.0,
                "Actual": 6.0,
                "Actual Cost (£)": 24500,
                "Start Q": 1,
                "Due Q": 2,
            },
            {
                "Metric ID": "SV-2AB-SKILLS",
                "Deliverable": "Level 3 apprenticeships",
                "Unit": "apprentices",
                "Budget (£)": 20000,
                "Target": 4.0,
                "Actual": 1.5,
                "Actual Cost (£)": 9600,
                "Start Q": 1,
                "Due Q": 8,
            },
            {
                "Metric ID": "SV-2C-COHORT",
                "Deliverable": "Priority-cohort placements",
                "Unit": "placements",
                "Budget (£)": 16000,
                "Target": 5.0,
                "Actual": 3.0,
                "Actual Cost (£)": 10800,
                "Start Q": 1,
                "Due Q": 6,
            },
            {
                "Metric ID": "OPS-ERP",
                "Deliverable": "Core ERP & intake form go-live",
                "Unit": "% complete",
                "Budget (£)": 12000,
                "Target": 100.0,
                "Actual": 100.0,
                "Actual Cost (£)": 12400,
                "Start Q": 1,
                "Due Q": 2,
            },
            {
                "Metric ID": "SME-PILOT",
                "Deliverable": "Tier-2 SME onboarding",
                "Unit": "SMEs",
                "Budget (£)": 10000,
                "Target": 18.0,
                "Actual": 15.0,
                "Actual Cost (£)": 9200,
                "Start Q": 1,
                "Due Q": 4,
            },
            {
                "Metric ID": "PA23-S71",
                "Deliverable": "PA23 s.71 annual KPI reports",
                "Unit": "reports",
                "Budget (£)": 8000,
                "Target": 3.0,
                "Actual": 1.0,
                "Actual Cost (£)": 2600,
                "Start Q": 1,
                "Due Q": 12,
            },
        ],
    },
}

CLEAN_COLS = [
    "Metric ID",
    "Deliverable",
    "Unit",
    "Budget (£)",
    "Target",
    "Actual",
    "Actual Cost (£)",
    "Start Q",
    "Due Q",
]


def _fmt_gbp(val):
    if val is None:
        return "—"
    rounded = int(round(val))
    if rounded < 0:
        return "-£" + f"{abs(rounded):,}"
    return "£" + f"{rounded:,}"


def _fmt_ratio(val):
    if val is None:
        return "—"
    return f"{val:.2f}"


def _planned_pct(quarter, start_q, due_q):
    start_q = int(start_q)
    due_q = max(start_q, int(due_q))
    if quarter < start_q:
        return 0.0
    if quarter >= due_q:
        return 1.0
    return (quarter - start_q + 1) / (due_q - start_q + 1)


def _compute_evm(edited_df, current_q, total_q):
    num_cols = ["Budget (£)", "Target", "Actual", "Actual Cost (£)", "Start Q", "Due Q"]
    df = edited_df.copy()
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    results = []
    bac = 0.0
    pv_total = 0.0
    ev_total = 0.0
    ac_total = 0.0
    red_count = 0

    for _, row in df.iterrows():
        budget = max(0.0, float(row["Budget (£)"]))
        target = max(0.0, float(row["Target"]))
        actual = max(0.0, float(row["Actual"]))
        ac = max(0.0, float(row["Actual Cost (£)"]))
        start_q = max(1, min(total_q, int(round(row["Start Q"]))))
        due_q = max(start_q, min(total_q, int(round(row["Due Q"]))))

        pv = budget * _planned_pct(current_q, start_q, due_q)
        raw_pct = (actual / target) if target > 0 else 0.0
        capped_pct = max(0.0, min(1.0, raw_pct))
        ev = budget * capped_pct

        sv = ev - pv
        cv = ev - ac
        spi = (ev / pv) if pv > 0 else None
        cpi = (ev / ac) if ac > 0 else None

        ratios = [r for r in (spi, cpi) if r is not None]
        if pv == 0 and ev == 0:
            rag = "⚪ NOT STARTED"
        elif not ratios:
            rag = "🟢 ON TRACK"
        else:
            worst = min(ratios)
            if worst >= 0.95:
                rag = "🟢 ON TRACK"
            elif worst >= 0.85:
                rag = "🟡 AT RISK"
            else:
                rag = "🔴 OFF TRACK"
                red_count += 1

        bac += budget
        pv_total += pv
        ev_total += ev
        ac_total += ac

        results.append(
            {
                "Metric ID": str(row["Metric ID"]),
                "Deliverable": str(row["Deliverable"]),
                "Unit": str(row["Unit"]),
                "Budget (£)": round(budget),
                "Target": target,
                "Actual": actual,
                "Capped %": round(capped_pct * 100, 1),
                "PV (£)": round(pv),
                "EV (£)": round(ev),
                "AC (£)": round(ac),
                "SV (£)": round(sv),
                "CV (£)": round(cv),
                "SPI": round(spi, 2) if spi is not None else None,
                "CPI": round(cpi, 2) if cpi is not None else None,
                "RAG Status": rag,
                "Start Q": start_q,
                "Due Q": due_q,
            }
        )

    sv_total = ev_total - pv_total
    cv_total = ev_total - ac_total
    spi_total = (ev_total / pv_total) if pv_total > 0 else None
    cpi_total = (ev_total / ac_total) if ac_total > 0 else None
    eac = (bac / cpi_total) if (cpi_total is not None and cpi_total > 0) else None
    vac = (bac - eac) if eac is not None else None
    tcpi = ((bac - ev_total) / (bac - ac_total)) if (bac - ac_total) > 0 else None

    # Cumulative baseline PV curve (Q0..total_q)
    q_axis = list(range(0, total_q + 1))
    pv_curve = [0.0]
    for q in range(1, total_q + 1):
        pv_q = sum(
            item["Budget (£)"] * _planned_pct(q, item["Start Q"], item["Due Q"])
            for item in results
        )
        pv_curve.append(pv_q)

    summary = {
        "bac": bac,
        "pv": pv_total,
        "ev": ev_total,
        "ac": ac_total,
        "sv": sv_total,
        "cv": cv_total,
        "spi": spi_total,
        "cpi": cpi_total,
        "eac": eac,
        "vac": vac,
        "tcpi": tcpi,
        "red_count": red_count,
        "q_axis": q_axis,
        "pv_curve": pv_curve,
    }
    return pd.DataFrame(results), summary


def _build_scurve(summary, current_q, total_q):
    q_axis = summary["q_axis"]
    tick_labels = ["Start"] + ["Q" + str(q) for q in range(1, total_q + 1)]

    fig = go.Figure()

    # Baseline Planned Value (PV)
    fig.add_trace(
        go.Scatter(
            x=q_axis,
            y=summary["pv_curve"],
            mode="lines+markers",
            name="Planned Value (PV)",
            line=dict(color="#64748B", width=2.5, dash="dash"),
            marker=dict(size=5),
        )
    )

    # Earned Value (EV) to reporting quarter (straight-line illustrative path from Q0)
    fig.add_trace(
        go.Scatter(
            x=[0, current_q],
            y=[0, summary["ev"]],
            mode="lines+markers",
            name="Earned Value (EV)",
            line=dict(color="#1D4ED8", width=3),
            marker=dict(size=8),
        )
    )

    # Actual Cost (AC) to reporting quarter (straight-line illustrative path from Q0)
    fig.add_trace(
        go.Scatter(
            x=[0, current_q],
            y=[0, summary["ac"]],
            mode="lines+markers",
            name="Actual Cost (AC)",
            line=dict(color="#B45309", width=3),
            marker=dict(size=8),
        )
    )

    # Horizontal BAC ceiling
    fig.add_trace(
        go.Scatter(
            x=[0, total_q],
            y=[summary["bac"], summary["bac"]],
            mode="lines",
            name="Budget at Completion (BAC)",
            line=dict(color="#10B981", width=1.8, dash="dot"),
        )
    )

    # EAC forecast projection line from current AC to contract end
    if summary["eac"] is not None and current_q < total_q:
        fig.add_trace(
            go.Scatter(
                x=[current_q, total_q],
                y=[summary["ac"], summary["eac"]],
                mode="lines+markers",
                name="Forecast EAC (Run-Rate)",
                line=dict(color="#B91C1C", width=2.2, dash="dot"),
                marker=dict(size=9, symbol="diamond"),
            )
        )

    fig.add_vline(
        x=current_q,
        line_width=1.5,
        line_dash="dash",
        line_color="rgba(148,163,184,0.7)",
    )

    fig.update_layout(
        height=390,
        margin=dict(l=20, r=20, t=36, b=20),
        xaxis=dict(
            title="Contract Quarter",
            tickvals=q_axis,
            ticktext=tick_labels,
        ),
        yaxis=dict(title="Cumulative Delivery Budget (£)", tickprefix="£"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
    )
    return fig


def render_evm_tracker():
    st.subheader("Post-Award Delivery Tracker & Earned Value Simulator")
    st.caption(
        "Deterministic Planned vs. Actual control panel keyed to engine.py metric IDs — "
        "denominated in real ringfenced delivery budget (never unverified £ social-value proxies). "
        "Individual KPI progress is capped at 100% so over-delivery cannot mask failing commitments."
    )

    with st.sidebar:
        st.subheader("EVM Scenario Controls")
        scenario_name = st.selectbox(
            "Load Contract Scenario",
            list(SCENARIOS.keys()),
            key="evm_scenario_select",
        )
        preset = SCENARIOS[scenario_name]
        total_q = preset["total_q"]
        current_q = st.slider(
            "Reporting Quarter",
            min_value=1,
            max_value=total_q,
            value=preset["current_q"],
            key="evm_q_" + scenario_name,
        )
        st.divider()
        st.caption(preset["note"])
        st.divider()
        st.caption(
            "RAG tolerances: Green ≥ 0.95 · Amber 0.85–0.94 · Red < 0.85 "
            "(evaluated on the weaker of SPI and CPI)."
        )

    base_df = pd.DataFrame(preset["rows"])[CLEAN_COLS]

    st.write("**Edit Actuals & Spend Live** *(double-click any cell in Actual or Actual Cost to simulate recovery)*")
    edited_df = st.data_editor(
        base_df,
        num_rows="fixed",
        hide_index=True,
        use_container_width=True,
        key="evm_editor_" + scenario_name,
        column_config={
            "Metric ID": st.column_config.TextColumn(disabled=True),
            "Deliverable": st.column_config.TextColumn(disabled=True),
            "Unit": st.column_config.TextColumn(disabled=True),
            "Budget (£)": st.column_config.NumberColumn(min_value=0, step=1000, format="£%d"),
            "Target": st.column_config.NumberColumn(min_value=0.0, step=0.5),
            "Actual": st.column_config.NumberColumn(min_value=0.0, step=0.5),
            "Actual Cost (£)": st.column_config.NumberColumn(min_value=0, step=500, format="£%d"),
            "Start Q": st.column_config.NumberColumn(min_value=1, max_value=total_q, step=1),
            "Due Q": st.column_config.NumberColumn(min_value=1, max_value=total_q, step=1),
        },
    )

    out_df, s = _compute_evm(edited_df, current_q, total_q)

    st.divider()

    # Executive KPI Strip
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Budget at Completion (BAC)", _fmt_gbp(s["bac"]))
    k2.metric(
        "Schedule Index (SPI)",
        _fmt_ratio(s["spi"]),
        _fmt_gbp(s["sv"]) + " SV",
    )
    k3.metric(
        "Cost Index (CPI)",
        _fmt_ratio(s["cpi"]),
        _fmt_gbp(s["cv"]) + " CV",
    )
    vac_label = (_fmt_gbp(s["vac"]) + " VAC") if s["vac"] is not None else None
    k4.metric("Forecast at Completion (EAC)", _fmt_gbp(s["eac"]), vac_label)

    # Secondary Governance & Control Strip
    if (s["spi"] is not None and s["spi"] < 0.85) or s["red_count"] >= 2:
        st.error(
            f"**PA23 Section 71 Governance Alert:** {s['red_count']} KPI(s) are **OFF TRACK** "
            f"(Portfolio SPI `{_fmt_ratio(s['spi'])}`, TCPI `{_fmt_ratio(s['tcpi'])}`). "
            "Trigger a 30-day collaborative remediation review before annual KPI publication."
        )
    elif s["red_count"] == 1 or (s["spi"] is not None and s["spi"] < 0.95):
        st.warning(
            f"**Watchlist:** {s['red_count']} KPI(s) off track "
            f"(Portfolio SPI `{_fmt_ratio(s['spi'])}`, TCPI `{_fmt_ratio(s['tcpi'])}`). "
            "Address variance at the next quarterly joint supplier workshop."
        )
    else:
        st.success(
            f"**On Track:** Portfolio tracking within tolerance "
            f"(SPI `{_fmt_ratio(s['spi'])}`, CPI `{_fmt_ratio(s['cpi'])}`, TCPI `{_fmt_ratio(s['tcpi'])}`)."
        )

    st.plotly_chart(
        _build_scurve(s, current_q, total_q),
        use_container_width=True,
        theme="streamlit",
    )
    st.caption(
        "Note: Planned Value assumes linear phasing between each deliverable's Start Q and Due Q. "
        "EV and AC connect straight-line from Start to your Q"
        + str(current_q)
        + " totals; EAC assumes current CPI persists."
    )

    with st.expander("Detailed KPI Variance Table (PV / EV / AC / SPI / CPI)", expanded=True):
        display_cols = [
            "Metric ID",
            "Deliverable",
            "Target",
            "Actual",
            "Capped %",
            "PV (£)",
            "EV (£)",
            "AC (£)",
            "SV (£)",
            "CV (£)",
            "SPI",
            "CPI",
            "RAG Status",
        ]
        st.dataframe(out_df[display_cols], hide_index=True, use_container_width=True)

        # Build PA23 s.71 CSV export with Portfolio Total row
        export_df = out_df[display_cols].copy()
        total_row = {
            "Metric ID": "PORTFOLIO",
            "Deliverable": "TOTAL (Q" + str(current_q) + " of " + str(total_q) + ")",
            "Target": None,
            "Actual": None,
            "Capped %": round((s["ev"] / s["bac"]) * 100, 1) if s["bac"] > 0 else 0.0,
            "PV (£)": round(s["pv"]),
            "EV (£)": round(s["ev"]),
            "AC (£)": round(s["ac"]),
            "SV (£)": round(s["sv"]),
            "CV (£)": round(s["cv"]),
            "SPI": round(s["spi"], 2) if s["spi"] is not None else None,
            "CPI": round(s["cpi"], 2) if s["cpi"] is not None else None,
            "RAG Status": "REMEDIATION" if s["red_count"] >= 2 else "MONITOR",
        }
        export_df = pd.concat([export_df, pd.DataFrame([total_row])], ignore_index=True)

        st.download_button(
            "Download PA23 s.71 EVM Variance Pack (.csv)",
            data=export_df.to_csv(index=False).encode("utf-8"),
            file_name="pa23_s71_evm_q" + str(current_q) + ".csv",
            mime="text/csv",
        )

    with st.expander("Formula Reference (EVM Controls)"):
        st.markdown(
            "- **Planned Value (`PV`)**: Budget value of work scheduled to finish by the reporting quarter.\n"
            "- **Earned Value (`EV`)**: Budget value of verified work delivered (`min(Actual / Target, 100%) × Budget`).\n"
            "- **Actual Cost (`AC`)**: Real cash spent delivering the programme (excluding Levy drawdown).\n"
            "- **Schedule Performance Index (`SPI = EV / PV`)**: `< 1.00` means behind schedule.\n"
            "- **Cost Performance Index (`CPI = EV / AC`)**: `< 1.00` means over budget.\n"
            "- **Estimate at Completion (`EAC = BAC / CPI`)**: Projected total spend assuming current cost efficiency continues.\n"
            "- **To-Complete Performance Index (`TCPI = (BAC - EV) / (BAC - AC)`)**: Efficiency needed on remaining funds to finish on budget."
        )
