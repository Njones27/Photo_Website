"""Open map data around the place, straight from Overture Maps on S3: PLACE=<id> python3 overture.py   (each kind of thing becomes a file in RICH_WORK/map/, which places around the same middle share)"""
import os, pyarrow.compute as pc, pyarrow.fs as fs, pyarrow.parquet as pq, sys, time
from concurrent.futures import ThreadPoolExecutor
REL='overturemaps-us-west-2/release/2026-12-16.0'
def get(theme,typ,box,to):
    (W,S,E,N),t=box,time.time(); s3=fs.S3FileSystem(anonymous=True,region='us-west-2'); 
    files=[f.path for f in s3.get_file_info(fs.FileSelector(f'{REL}/theme={theme}/type={typ}')) if f.size]
    def one(p):
        f=pq.ParquetFile(s3.open_input_file(p)); md=f.metadata; hit=[]; names=[md.schema.column(i).path for i in range(md.num_columns)]; ix={k:names.index('bbox.'+k) for k in('xmin','xmax','ymin','ymax')}
        for g in range(md.num_row_groups):
            r=md.row_group(g); st={k:r.column(i).statistics for k,i in ix.items()}
            if st['xmin'].min<=E and st['xmax'].max>=W and st['ymin'].min<=N and st['ymax'].max>=S: hit.append(g)
        if not hit: return None
        T=f.read_row_groups(hit); b=T['bbox'].combine_chunks(); x=lambda k:pc.struct_field(b,k)
        return T.filter(pc.and_(pc.and_(pc.less(x('xmin'),E),pc.greater(x('xmax'),W)),pc.and_(pc.less(x('ymin'),N),pc.greater(x('ymax'),S))))
    with ThreadPoolExecutor(24) as ex: out=[t for t in ex.map(one,files) if t is not None and t.num_rows]
    import pyarrow as pa; T=pa.concat_tables(out,promote_options='permissive'); pq.write_table(T,to+'.part'); os.replace(to+'.part',to); print(typ,len(files),T.num_rows,round(time.time()-t),flush=True)
if __name__ == '__main__':
    from data import frame, maps
    for what in sys.argv[1:] or ['transportation/segment', 'base/infrastructure', 'base/land_use', 'base/land', 'base/water', 'buildings/building']:
        to=maps(what.split('/')[1]); os.makedirs(os.path.dirname(to), exist_ok=True); os.path.exists(to) or get(*what.split('/'), frame(), to)
