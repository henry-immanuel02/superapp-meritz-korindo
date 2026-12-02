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
st.title('Reconcile – Earned Premium')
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
key = str(path) + ':' + str(path.stat().st_mtime_ns)
if st.session_state.get('base_key') != key:
    st.session_state.base_key = key
    st.session_state.current = base.replace_schema_metadata(None)
    st.session_state.applied = set()
current = st.session_state.current
c1,c2,c3 = st.columns(3)
c1.metric('Historical rows', f'{base.num_rows:,}')
c2.metric('Current rows', f'{current.num_rows:,}')
c3.metric('Columns', len(cols))

buf = BytesIO()
with pd.ExcelWriter(buf, engine='openpyxl') as writer:
    pd.DataFrame(columns=cols).to_excel(writer, index=False, sheet_name='Data')
    pd.DataFrame({'Column':cols, 'Data type':[str(f.type) for f in schema], 'Nullable':[f.nullable for f in schema]}).to_excel(writer,index=False,sheet_name='Schema')
st.download_button('Download Excel template', buf.getvalue(), 'Earned_Premium_Template.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
with st.expander('Expected column schema'):
    st.dataframe(pd.DataFrame({'Column':cols,'Type':[str(f.type) for f in schema]}), hide_index=True)

st.subheader('Upload additional data')
upload = st.file_uploader('Upload Excel (.xlsx)', type=['xlsx'])
if upload:
    raw = upload.getvalue()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        book = pd.ExcelFile(BytesIO(raw), engine='openpyxl')
        sheet = st.selectbox('Worksheet', book.sheet_names, index=book.sheet_names.index('Data') if 'Data' in book.sheet_names else 0)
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
                    st.success(f'Validated {incoming.num_rows:,} rows.')
                    st.dataframe(incoming.slice(0,100).to_pandas(), hide_index=True)
                    old = current.to_pandas()
                    new = incoming.to_pandas()
                    combined = pd.concat([old,new], ignore_index=True)
                    duplicates = int(combined.duplicated().iloc[len(old):].sum())
                    if duplicates:
                        st.warning(f'{duplicates:,} incoming rows exactly match earlier rows. Business-key duplicates are not checked.')
                    allow = st.checkbox('Allow exact duplicate rows') if duplicates else True
                    token = (digest,sheet)
                    if token in st.session_state.applied:
                        st.info('This file and worksheet have already been appended in this session.')
                    elif st.button('Validate & Append Data', disabled=not allow, type='primary'):
                        st.session_state.current = pa.concat_tables([current,incoming])
                        st.session_state.applied.add(token)
                        st.rerun()
    except Exception as e:
        st.error(f'Cannot process upload: {e}')

st.subheader('Combined database preview')
st.dataframe(st.session_state.current.slice(0,1000).to_pandas(), hide_index=True)
st.caption('Preview limited to 1,000 rows. Changes are session-only; the GitHub source is not modified.')
if st.button('Prepare combined Parquet download'):
    out = BytesIO()
    pq.write_table(st.session_state.current, out)
    st.download_button('Download updated Parquet', out.getvalue(), 'Reconcile_updated.parquet', 'application/octet-stream')
if st.button('Reset to historical database'):
    st.session_state.current = base.replace_schema_metadata(None)
    st.session_state.applied = set()
    st.rerun()
