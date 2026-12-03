import streamlit as st

def executive_style():
    st.markdown('''<style>
    .stApp {background:#f3f6fa;color:#14243a;}
    [data-testid="stSidebar"] {background:#14243a;}
    [data-testid="stSidebar"] * {color:#e6edf7 !important;}
    [data-testid="stSidebar"] button {background:#253c58;border:1px solid #526780;}
    .block-container {max-width:1500px;padding-top:2.5rem;}
    h1,h2,h3 {color:#14243a !important;letter-spacing:-.025em;}
    [data-testid="stMetric"] {background:white;border:1px solid #dce4ef;border-top:3px solid #217f82;border-radius:10px;padding:18px;box-shadow:0 3px 12px #14243a0a;}
    [data-testid="stForm"] {background:white;border:1px solid #dce4ef;border-radius:12px;padding:22px;}
    .stButton button,.stDownloadButton button {border-radius:7px;font-weight:600;}
    div[data-testid="stDataFrame"] {border:1px solid #dce4ef;border-radius:8px;overflow:hidden;}
    .exec-banner {background:linear-gradient(110deg,#14243a,#254c65);color:white;border-radius:12px;padding:24px 30px;margin-bottom:20px;}
    .exec-banner b {font-size:24px;display:block;letter-spacing:-.4px;}
    .exec-banner span {font-size:13px;color:#c5d7e8;}

    .exec-table-wrap {background:#fff;border:1px solid #d5dfea;border-radius:12px;overflow:auto;box-shadow:0 4px 16px #14243a0b;margin:8px 0 14px;scrollbar-color:#9caec1 #edf2f7;}
    .exec-table {border-collapse:separate !important;border-spacing:0 !important;width:100%;font-size:13px;line-height:1.5;white-space:nowrap;color:#24364b;}
    .exec-table th,.exec-table td {padding:12px 16px !important;border:0 !important;border-bottom:1px solid #e2e8f0 !important;text-align:left;}
    .exec-table thead th {position:sticky;top:0;z-index:3;background:#173451 !important;color:#fff !important;font-size:11px;font-weight:700;letter-spacing:.055em;border-bottom:3px solid #28a39c !important;}
    .exec-table tbody td {background:#fff;}
    .exec-table tbody tr:nth-child(even) td {background:#f2f6fb;}
    .exec-table tbody tr:hover td {background:#e3f1f3;}
    .exec-table th:first-child,.exec-table td:first-child {position:sticky;left:0;box-shadow:2px 0 3px #14243a15;}
    .exec-table th:first-child {z-index:4;}
    .exec-table td:first-child {z-index:2;font-weight:650;color:#173451;}
    .exec-table .num {text-align:right;font-variant-numeric:tabular-nums;}
    .exec-table .year {text-align:right;color:#53677e;font-variant-numeric:tabular-nums;}
    .exec-table .negative {color:#a43843;}
    .exec-table .muted {color:#8190a3;}
    </style>''',unsafe_allow_html=True)


def executive_table(df, *, height=460):
    """Render only supplied rows; escape all database values before HTML output."""
    import pandas as pd
    from pandas.api.types import is_numeric_dtype, is_datetime64_any_dtype
    from html import escape
    from numbers import Real
    from datetime import date, datetime

    columns = list(df.columns)
    numeric = [is_numeric_dtype(df[c]) for c in columns]
    def cell(value, col, is_num):
        if pd.isna(value):
            return '<td class="muted">—</td>'
        if isinstance(value, (date, datetime)):
            return '<td>' + escape(value.strftime('%d %b %Y')) + '</td>'
        if is_num and isinstance(value, Real):
            if str(col).upper() == 'YEAR':
                return f'<td class="year">{int(value)}</td>'
            if any(k in str(col).upper() for k in ('PREMIUM','COMM','DISCOUNT','VAT','EARNED')):
                s = f'{abs(value):,.2f}'
                return f'<td class="num {"negative" if value < 0 else ""}">{"("+s+")" if value < 0 else s}</td>'
            return '<td class="num">' + escape(str(value)) + '</td>'
        return '<td>' + escape(str(value)) + '</td>'
    head = ''.join(f'<th class="{"num" if n else ""}" scope="col">{escape(str(c))}</th>' for c,n in zip(columns,numeric))
    rows = ''.join('<tr>'+''.join(cell(v,c,n) for v,c,n in zip(row,columns,numeric))+'</tr>' for row in df.itertuples(index=False,name=None))
    if not rows:
        rows = f'<tr><td colspan="{max(1,len(columns))}" class="muted">No records available</td></tr>'
    st.markdown(f'<div class="exec-table-wrap" style="max-height:{int(height)}px" tabindex="0" role="region" aria-label="Data table"><table class="exec-table"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>', unsafe_allow_html=True)


def executive_table(df, height=None, **kwargs):
    import streamlit as st

    kwargs.setdefault("width", "stretch")
    kwargs.setdefault("hide_index", True)

    if height is not None:
        kwargs["height"] = height

    return st.dataframe(df, **kwargs)
