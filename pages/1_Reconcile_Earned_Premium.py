from pathlib import Path
from io import BytesIO
import hashlib
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import streamlit as st

st.set_page_config(page_title='Reconcile – Earned Premium', layout='wide')
from auth import require_login
require_login()
from earned import add_ri, calculate, REQUIRED
from style import executive_style
from datetime import date
executive_style()
st.markdown('<div class="exec-banner"><span>ACTUARIAL INTELLIGENCE / PREMIUM ANALYTICS</span><b>Reconcile — Earned Premium</b><span>Portfolio data management · Daily pro-rata earning engine</span></div>',unsafe_allow_html=True)
root = Path(__file__).resolve().parents[1]
path = root / 'data' / 'Reconcile 2017-2025.parquet'
if not path.exists():
    path = root / 'Reconcile 2017-2025.parquet'
if not path.exists():
    st.error('Place Reconcile 2017-2025.parquet in the data folder or repository root.')
    st.stop()

@st.cache_data
def load_base(filename, modified):
    return pq.read_table(filename)

try:
    base = load_base(str(path), path.stat().st_mtime_ns)
except Exception as e:
    st.error(f'Cannot read historical database: {e}')
    st.stop()
schema = base.schema.remove_metadata()
cols = schema.names
missing = [c for c in REQUIRED if c not in cols]
if missing:
    st.error('Required columns missing: ' + ', '.join(missing))
    st.stop()
key = str(path) + ':' + str(path.stat().st_mtime_ns)
if st.session_state.get('base_key') != key:
    st.session_state.base_key = key
    st.session_state.current = base.replace_schema_metadata(None)
    st.session_state.applied = set()
    st.session_state.pop("earned_result", None)
current = st.session_state.current
c1,c2,c3 = st.columns(3)
c1.metric('Historical rows', f'{base.num_rows:,}')
c2.metric('Current rows', f'{current.num_rows:,}')
c3.metric('Columns', len(cols))

@st.cache_data
def template_bytes(cols, types, nullable):
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as writer:
        pd.DataFrame(columns=cols).to_excel(writer, index=False, sheet_name='Data')
        pd.DataFrame({'Column':cols, 'Data type':types, 'Nullable':nullable}).to_excel(writer,index=False,sheet_name='Schema')
    return buf.getvalue()
st.download_button('Download Excel template', template_bytes(cols,[str(f.type) for f in schema],[f.nullable for f in schema]), 'Earned_Premium_Template.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
with st.expander('Expected column schema'):
    st.dataframe(pd.DataFrame({'Column':cols,'Type':[str(f.type) for f in schema]}), hide_index=True)

st.subheader('Upload additional data')
upload = st.file_uploader('Upload Excel (.xlsx)', type=['xlsx'],key=f'upload_{st.session_state.get("upload_version",0)}')
if upload:
    raw = upload.getvalue()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        book = pd.ExcelFile(BytesIO(raw), engine='openpyxl')
        sheet = st.selectbox('Worksheet', book.sheet_names, index=book.sheet_names.index('Data') if 'Data' in book.sheet_names else 0)
        if (digest,sheet) in st.session_state.applied:
            st.info('Already appended in this session.')
        else:
            header = pd.read_excel(book, sheet_name=sheet, header=None, nrows=1, keep_default_na=False).iloc[0].tolist()
            if header != cols:
                st.error('Headers must match exactly, including order and capitalization.')
                st.write('Missing:', [c for c in cols if c not in header])
                st.write('Unexpected:', [c for c in header if c not in cols])
                st.write('Expected order:', cols)
                st.write('Uploaded order:', header)
            else:
                df = pd.read_excel(book, sheet_name=sheet, dtype=object, keep_default_na=False)
                df = df.replace('', None)
                if df.empty:
                    st.error('The worksheet has no data rows.')
                else:
                    arrays = []
                    errors = []
                    for field in schema:
                        s = df[field.name]
                        try:
                            if pa.types.is_integer(field.type) or pa.types.is_floating(field.type):
                                s = pd.to_numeric(s, errors='raise')
                            elif pa.types.is_timestamp(field.type) or pa.types.is_date(field.type):
                                s = pd.to_datetime(s, errors='raise')
                            elif pa.types.is_string(field.type) or pa.types.is_large_string(field.type):
                                s = s.map(lambda x: None if pd.isna(x) else str(x))
                            a = pa.Array.from_pandas(s, type=field.type, safe=True)
                            if not field.nullable and a.null_count:
                                raise ValueError('Null values are not allowed')
                            arrays.append(a)
                        except Exception as e:
                            errors.append(f'{field.name}: {e}')
                    if errors:
                        st.error('Data validation failed.')
                        for err in errors: st.write(err)
                    else:
                        incoming = pa.Table.from_arrays(arrays, schema=schema)
                        token = (digest,sheet)
                        if token in st.session_state.applied:
                            st.info('This file and worksheet have already been appended in this session.')
                        else:
                            # Validate derived values before committing; no full pandas copy.
                            add_ri(incoming)
                            st.session_state.current = pa.concat_tables([current,incoming])
                            st.session_state.applied.add(token)
                            st.session_state.pop('earned_result',None)
                            st.session_state['upload_notice'] = f'Appended {incoming.num_rows:,} rows.'
                            st.rerun()
    except Exception as e:
        st.error(f'Cannot process upload: {e}')

if st.session_state.get('upload_notice'):
    st.success(st.session_state.pop('upload_notice'))

@st.fragment
def preview():
    st.subheader('Portfolio data preview')
    t=st.session_state.current
    size=st.selectbox('Rows per page',[25,50,100,250],index=1)
    pages=max(1,(t.num_rows+size-1)//size)
    page=st.number_input('Page',min_value=1,max_value=pages,value=1,step=1,key=f'preview_{size}_{pages}')
    part=t.slice((page-1)*size,size)
    part=add_ri(part)
    part=part.select(['COB']+[c for c in part.column_names if c!='COB'])
    st.dataframe(part.to_pandas(),hide_index=True,use_container_width=True)
    st.caption(f'Page {page:,} of {pages:,} · {t.num_rows:,} records · Only current page converted to pandas')
preview()
st.caption('Uploads are session-only. Exact repeated file/worksheet is blocked; distinct files with overlapping records are not automatically deduplicated.')
if st.button('Reset to historical database'):
    st.session_state.current=base.replace_schema_metadata(None)
    st.session_state.applied=set()
    st.session_state['upload_version']=st.session_state.get('upload_version',0)+1
    st.session_state.pop('earned_result',None)
    st.rerun()
if st.button('Prepare combined Parquet download'):
    out=BytesIO()
    pq.write_table(add_ri(st.session_state.current),out)
    st.download_button('Download updated Parquet',out.getvalue(),'Reconcile_updated.parquet','application/octet-stream')

st.divider()
st.subheader('Earned premium calculation')
if st.button('Calculate Earned Premium',type='primary'):
    st.session_state['show_calculation']=True
if st.session_state.get('show_calculation'):
    as_at=st.date_input('As At',value=date.today(),min_value=date(1900,1,1),max_value=date(2199,12,31))
    year=as_at.year
    years=st.multiselect('Earned periods (calendar years)',list(range(year,1899,-1)),default=list(range(year,year-5,-1)),key=f'years_{year}')
    inclusive=st.checkbox('Include expiry date in coverage',value=False,help='Default: inception inclusive, expiry exclusive, As At inclusive.')
    st.caption('Blank monetary components treated as zero. No rounding at policy level. All amounts must share the same reporting currency.')
    settings=(as_at,tuple(sorted(years)),inclusive)
    if st.button('Run calculation',type='primary',disabled=not years):
        st.session_state.pop('earned_result',None)
        try:
            with st.spinner('Calculating selected years…'):
                result=calculate(add_ri(st.session_state.current),as_at,years,inclusive)
                st.session_state.earned_result=(settings,result)
        except Exception as e:
            st.error(str(e))
    saved=st.session_state.get('earned_result')
    if saved and saved[0]==settings:
        result=saved[1]
        m=st.columns(3)
        for c,label,col in zip(m,['Gross earned premium','RI earned premium','Net earned premium'],result.columns[2:]):
            c.metric(label,f'{result[col].sum():,.2f}')
        st.dataframe(result,hide_index=True,use_container_width=True,column_config={c:st.column_config.NumberColumn(c,format='accounting') for c in result.columns[2:]})
        out=BytesIO()
        with pd.ExcelWriter(out,engine='openpyxl') as writer:
            result.to_excel(writer,index=False,sheet_name='Earned Premium')
            for metric in result.columns[2:]:
                result.pivot(index='COB',columns='YEAR',values=metric).fillna(0).reset_index().to_excel(writer,index=False,sheet_name={'GROSS_EARNED_PREMIUM':'Gross EP','RI_EARNED_PREMIUM':'RI EP','NET_EARNED_PREMIUM':'Net EP'}[metric])
            pd.DataFrame({'Parameter':['As At','Years','Expiry inclusive','As At inclusive','Blank amounts'],'Value':[str(as_at),', '.join(map(str,sorted(years))),str(inclusive),'True','Zero']}).to_excel(writer,index=False,sheet_name='Parameters')
            from openpyxl.styles import Font,PatternFill,Alignment
            for ws in writer.book.worksheets:
                ws.freeze_panes='B2'; ws.auto_filter.ref=ws.dimensions
                for cell in ws[1]:
                    cell.fill=PatternFill('solid',fgColor='14243A'); cell.font=Font(color='FFFFFF',bold=True)
                for cells in ws.columns:
                    ws.column_dimensions[cells[0].column_letter].width=min(38,max(15,len(str(cells[0].value))+3))
                    for cell in cells[1:]:
                        if isinstance(cell.value,(float,int)) and not (ws.title=='Earned Premium' and cell.column==2): cell.number_format='#,##0.00;[Red](#,##0.00);–'
        st.download_button('Download Earned Premium Excel',out.getvalue(),f'Earned_Premium_{as_at}.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',type='primary')
    elif saved:
        st.info('Parameters changed. Run calculation again to refresh results.')
