import csv, tempfile, shutil, json, os, re, threading, uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

DB = Path('/data/profiles.json')
LOCK = threading.Lock()
BUSY = threading.Lock()
UTC = timezone.utc
DAY = timedelta(days=1)
SEC = timedelta(seconds=1)
PERIODS = ['today','yesterday','24h','7d','month','previous','days','all','fixed']


class Invalid(Exception):
    pass


class Split(Exception):
    pass


def core(path):
    req = Request('http://supervisor/core/api/' + path,
                  headers={'Authorization': 'Bearer ' + os.environ['SUPERVISOR_TOKEN']})
    with urlopen(req, timeout=40) as r:
        if path.startswith('history/'):
            raw = r.read(4194305)
            if len(raw)>4194304:
                raise Split
            return json.loads(raw)
        return json.load(r)


def registry(files=False):
    """Only expose entity-to-platform mappings, never the full registry."""
    import websocket
    from contextlib import closing
    with closing(websocket.create_connection('ws://supervisor/core/websocket',
                                             timeout=10, suppress_origin=True)) as ws:
        if json.loads(ws.recv()).get('type') != 'auth_required':
            raise Invalid('WebSocket handshake')
        ws.send(json.dumps(dict(type='auth', access_token=os.environ['SUPERVISOR_TOKEN'])))
        if json.loads(ws.recv()).get('type') != 'auth_ok':
            raise Invalid('WebSocket authentication')
        ws.send(json.dumps(dict(id=1, type='config/entity_registry/list')))
        result = json.loads(ws.recv())
        if result.get('id') != 1 or not result.get('success'):
            raise Invalid('Entity registry unavailable')
        if files:
            return {e['entity_id']:e['config_entry_id'] for e in result['result']
                    if e.get('platform')=='file' and e.get('config_entry_id') and not e.get('disabled_by')}
        return {entry['entity_id']: entry['platform'] for entry in result['result']
                if entry.get('platform') and entry.get('entity_id')}


def profiles():
    return json.loads(DB.read_text()) if DB.exists() else []


def bounds(p, zone, now=None):
    now = (now or datetime.now(zone)).replace(microsecond=0)
    today = now.replace(hour=0, minute=0, second=0)
    month = today.replace(day=1)
    mode = p['period']
    end = now.astimezone(UTC) + SEC
    if mode == 'fixed':
        def parse(s):
            try:
                d = datetime.fromisoformat(s)
                if d.tzinfo or d.microsecond or not 1970 <= d.year <= 9998:
                    raise ValueError
                u = d.replace(tzinfo=zone).astimezone(UTC)
                if u.astimezone(zone).replace(tzinfo=None) != d:
                    raise ValueError
                return u
            except (ValueError,TypeError):
                raise Invalid('Bitte gültige Ortszeiten eingeben.')
        start, end = parse(p.get('start')), parse(p.get('end')) + SEC
    elif mode == 'days':
        days = p.get('days')
        if type(days) is not int or days < 1 or days > (end-datetime(1970,1,1,tzinfo=UTC)).days:
            raise Invalid('Bitte eine positive ganze Tageszahl ab 1 wählen (frühestens ab 1970).')
        start = end - days*DAY
    elif mode == 'all':
        start = datetime(1970,1,1,tzinfo=UTC)
    elif mode in ('24h','7d'):
        start = end - (DAY if mode == '24h' else 7*DAY)
    elif mode == 'previous':
        start, end = (month-DAY).replace(day=1), month
    elif mode == 'yesterday':
        start, end = today-DAY, today
    else:
        start = month if mode == 'month' else today
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    if start >= end:
        raise Invalid('Das Ende liegt vor dem Beginn.')
    return start, end


def change(data, zone):
    with LOCK:
        items = profiles()
        key = data.get('id')
        old = next((p for p in items if p['id']==key), None)
        if key and (not old or old['revision'] != data.get('revision')):
            raise Invalid('Profil wurde zwischenzeitlich geändert. Bitte neu laden.')
        if data.get('delete') and old:
            items.remove(old)
        else:
            ids = data.get('ids')
            if not isinstance(ids,list) or not ids or not all(isinstance(i,str) and re.fullmatch(r'[a-z0-9_]+\.[a-z0-9_]+',i) for i in ids):
                raise Invalid('Bitte Entitäten auswählen.')
            name = data.get('name','').strip()
            if not name or len(name)>80 or data.get('format') not in MIME or data.get('period') not in PERIODS:
                raise Invalid('Bitte Name, Zeitraum und Format prüfen.')
            if any(i['name'].casefold()==name.casefold() and i!=old for i in items):
                raise Invalid('Dieser Profilname ist bereits vergeben.')
            p = dict(id=key or uuid.uuid4().hex, revision=uuid.uuid4().hex,
                     name=name, ids=list(dict.fromkeys(ids)),period=data['period'],format=data['format'])
            if data.get('source')=='file':
                entry,_=file_source({'ids':p['ids']})
                p.update(source='file',entry=entry,tests=data.get('tests') is not False)
            if p['period']=='days':
                p['days']=data.get('days')
            if p['period']=='fixed':
                p.update(start=data.get('start'),end=data.get('end'))
            bounds(p,zone)
            if old:
                items[items.index(old)] = p
            else:
                items.append(p)
        tmp = DB.with_suffix('.tmp')
        tmp.write_text(json.dumps(items))
        tmp.replace(DB)
        return items


def safe(s):
    s = str(s or '')
    return "'"+s if re.match(r'^[\s\x00-\x1f]*[=+@-]',s) else s


def chunks(t, stop, ids):
    # Split long periods until the decoded batch fits comfortably in memory.
    rows = []
    try:
        for i in range(0,len(ids),6):
            batch = ids[i:i+6]
            q = urlencode(dict(filter_entity_id=','.join(batch),end_time=stop.isoformat(),
                               significant_changes_only=0,skip_initial_state=1))
            for group in core('history/period/'+(t-SEC).strftime('%Y-%m-%dT%H:%M:%SZ')+'?'+q):
                for s in group:
                    stamp = datetime.fromisoformat(s.get('last_updated') or s['last_changed'])
                    if t<=stamp<stop and s['entity_id'] in batch:
                        rows.append((stamp,s))
                        if len(rows)>15000 and stop-t>SEC:
                            raise Split
    except Split:
        if stop-t<=SEC:
            raise Invalid('Zu viele Daten innerhalb einer Sekunde. Bitte weniger Entitäten auswählen.')
    else:
        rows.sort(key=lambda pair:(pair[0],pair[1]['entity_id']))
        yield rows
        return
    rows.clear()
    mid = t + SEC * ((stop-t)//SEC//2)
    yield from chunks(t,mid,ids)
    yield from chunks(mid,stop,ids)


XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
MIME = {'csv':'text/csv', 'xlsx':XLSX, 'json':'application/json'}
HEADERS = ['Ortszeit','Zeitstempel UTC','Entitäts-ID','Name','Wert','Einheit','UTC-Versatz']
DISPLAY = '%d.%m.%Y %H:%M:%S'
SHEET_ROWS = 1048575


def tabular(stamp, state, zone):
    local = stamp.astimezone(zone)
    offset = local.strftime('%z')
    attrs = state.get('attributes') or {}
    return (local.replace(tzinfo=None,microsecond=0),
            stamp.astimezone(UTC).replace(tzinfo=None,microsecond=0),
            state['entity_id'], str(attrs.get('friendly_name') or ''), str(state['state']),
            str(attrs.get('unit_of_measurement') or ''), 'UTC'+offset[:3]+':'+offset[3:])


def csv_row(row):
    local, utc, entity, name, value, unit, offset = row
    number = re.fullmatch(r'-?\d+(?:\.\d+)?',value)
    return [local.strftime(DISPLAY),utc.strftime(DISPLAY),entity,safe(name),
            value.replace('.',',') if number else safe(value),safe(unit),offset]


class Excel:
    def __init__(self, book):
        self.book = book
        self.date = book.add_format({'num_format':'dd.mm.yyyy hh:mm:ss'})
        self.header = book.add_format({'bold':True,'bg_color':'#006E91','font_color':'white','valign':'vcenter'})
        self.sheet = None

    def finish(self):
        if self.sheet is not None:
            self.sheet.autofilter(0,0,self.last,len(HEADERS)-1)

    def append(self, count, row):
        pos = count % SHEET_ROWS + 1
        if pos == 1:
            self.finish()
            self.sheet = self.book.add_worksheet('Verlauf '+str(count//SHEET_ROWS+1))
            self.sheet.freeze_panes(1,1)
            self.sheet.set_row(0,24)
            for col,width in enumerate((24,24,44,36,19,14,17)):
                self.sheet.set_column(col,col,width)
            self.sheet.write_row(0,0,HEADERS,self.header)
        self.last = pos
        for col,v in enumerate(row):
            if col < 2:
                self.sheet.write_datetime(pos,col,v,self.date)
            elif col == 4 and re.fullmatch(r'-?(?:0|[1-9]\d*)(?:\.\d+)?',v) and len(v.lstrip('-').replace('.','')) <= 15:
                self.sheet.write_number(pos,col,float(v))
            else:
                self.sheet.write_string(pos,col,v)


def download_name(profile, zone):
    """Use the Home Assistant clock and encode Unicode for the HTTP header."""
    from urllib.parse import quote
    stamp = datetime.now(zone).strftime('%Y%m%d.%H%M%S')
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', '_', profile['name']).strip(' .') or 'Export'
    name = name.encode('utf-8')[:230].decode('utf-8', 'ignore')
    return quote(f"{name}_{stamp}.{profile['format']}", safe='()')


def export(p,zone):
    import xlsxwriter
    from contextlib import ExitStack
    filename = download_name(p,zone)
    start,end = bounds(p,zone)
    fmt = p['format']
    out = (tempfile.TemporaryFile(mode='w+b',dir=DB.parent) if fmt=='xlsx' else
           tempfile.TemporaryFile(mode='w+', encoding='utf-8', newline='',dir=DB.parent))
    try:
        with ExitStack() as stack:
            if fmt=='xlsx':
                book = stack.enter_context(xlsxwriter.Workbook(out,{'constant_memory':True,'tmpdir':str(DB.parent)}))
                excel = Excel(book)
            elif fmt=='csv':
                writer = csv.writer(out,delimiter=';')
                out.write('\ufeff')
                writer.writerow(HEADERS)
            else:
                out.write('[')
            count,seen = 0,set()
            for rows in chunks(start,end,p['ids']):
                for stamp,s in rows:
                    seen.add(s['entity_id'])
                    if fmt=='csv':
                        writer.writerow(csv_row(tabular(stamp,s,zone)))
                    elif fmt=='xlsx':
                        excel.append(count,tabular(stamp,s,zone))
                    else:
                        if count:
                            out.write(',\n')
                        out.write(json.dumps(s,ensure_ascii=False))
                    count += 1
                    if count%10000==0 and shutil.disk_usage(DB.parent).free<128*1024*1024:
                        raise Invalid('Zu wenig freier Speicher für den Export.')
            if not count:
                raise Invalid('Keine Verlaufseinträge. Zeitraum und Recorder-Aufbewahrung prüfen.')
            if fmt=='xlsx':
                excel.finish()
            elif fmt=='json':
                out.write(']')
        out.flush()
        out.seek(0)
        return out, {'X-File':filename,
            'X-Count':str(count),'X-Missing':str(len(p['ids'])-len(seen))}
    except Exception:
        out.close()
        raise


ROOT = Path('/homeassistant')


def file_source(d):
    """Derive the file from the registered entity, never a path from the browser."""
    ids=d.get('ids')
    if not isinstance(ids,list) or len(ids)!=1 or not isinstance(ids[0],str) or not ids[0].startswith(('notify.','sensor.')):
        raise Invalid('Pro Dateiprofil genau eine Datei-Entität wählen.')
    try:
        entry_id=registry(files=True).get(ids[0])
    except Exception:
        raise Invalid('Entitätsregister nicht erreichbar. Bitte erneut versuchen.') from None
    if not entry_id:
        raise Invalid('Die ausgewählte Datei-Entität ist nicht mehr registriert.')
    if d.get('entry') and d['entry']!=entry_id:
        raise Invalid('Die Zuordnung hat sich geändert. Bitte Profil überprüfen und neu speichern.')
    try:
        with os.fdopen(open_relative(('.storage','core.config_entries')),'rb') as src:
            matches=[item for item in json.load(src)['data']['entries']
                     if item.get('domain')=='file' and item.get('entry_id')==entry_id]
        if len(matches)!=1:
            raise ValueError
        cfg={**matches[0]['data'],**matches[0].get('options',{})}
        path=Path(cfg['file_path'])
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        raise Invalid('Dateizuordnung nicht lesbar. App aktualisieren und die Datei-Integration prüfen.') from None
    if cfg.get('platform')!=ids[0].split('.')[0]:
        raise Invalid('Datei-Entität und Konfiguration stimmen nicht überein.')
    if not path.is_relative_to('/config') or path.suffix.lower()!='.csv' or any(part.startswith('.') for part in path.parts[2:]):
        raise Invalid('Unterstützt werden CSV-Zählerprotokolle unter /config ohne versteckte Ordner.')
    return entry_id,path.relative_to('/config')


def open_relative(parts):
    """Open below the mounted config directory without following symbolic links."""
    flags=os.O_RDONLY | os.O_NOFOLLOW
    directory=os.open(ROOT,flags | os.O_DIRECTORY)
    try:
        for folder in parts[:-1]:
            child=os.open(folder,flags | os.O_DIRECTORY,dir_fd=directory)
            os.close(directory)
            directory=child
        return os.open(parts[-1],flags | os.O_NONBLOCK,dir_fd=directory)
    finally:
        os.close(directory)


COLUMNS = ['Erfassungszeitpunkt','Sensor-ID','Zählerstand','Einheit','Letzte Sensormeldung','Status']


def meter_time(value,zone):
    try:
        return datetime.strptime(value,DISPLAY)
    except ValueError:
        if 'T' not in value:
            raise
        parsed=datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            raise ValueError
        return parsed.astimezone(zone).replace(tzinfo=None,microsecond=0)


def readings(d, stats):
    import stat
    _,filename=file_source(d)
    zone=d['zone']
    start,end=bounds(d,zone)
    try:
        fd = open_relative(filename.parts)
    except OSError:
        raise Invalid('Die zugeordnete CSV-Datei fehlt oder ist nicht lesbar. Erste Ablesung und Dateifreigabe prüfen.')
    with os.fdopen(fd,'rb') as src:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise Invalid('Eine reguläre CSV-Datei ist erforderlich.')
        while raw := src.readline(16385):
            if len(raw)>16384:
                raise Invalid('Unerwartet lange Zeile in der Zählerdatei.')
            try:
                line=raw.decode('utf-8-sig').strip()
                if not line or line.startswith(('Erfassungszeitpunkt;', 'Home Assistant notifications (Log started:')) or not line.strip('-'):
                    continue
                row=next(csv.reader([line],delimiter=';',strict=True))
                if len(row)==5:
                    row.insert(4,'')
                stamp,sensor,value,unit,reported,status=row
                stamp=meter_time(stamp,zone)
                reported=meter_time(reported,zone) if reported else None
                if (not re.fullmatch(r'sensor\.[a-z0-9_]+',sensor) or
                    not re.fullmatch(r'[A-Z0-9_]+',status) or len(unit)>50 or
                    (not value and not status.endswith('_FEHLT')) or
                    (value and not re.fullmatch(r'-?\d{1,30}(?:[.,]\d{1,30})?',value))):
                    raise ValueError
            except (ValueError,OverflowError,csv.Error,StopIteration):
                stats['invalid']+=1
                continue
            if (start<=stamp.replace(tzinfo=zone).astimezone(UTC)<end and
                (d.get('tests',True) or not status.startswith('TEST'))):
                yield stamp,sensor,value.replace('.',','),unit,reported,status


def meter_export(d):
    from collections import deque
    from contextlib import ExitStack
    import xlsxwriter
    fmt=d.get('format')
    stats={'invalid':0,'count':0}
    if fmt=='preview':
        preview=deque(maxlen=50)
        for row in readings(d,stats):
            stats['count']+=1
            preview.append([x.strftime(DISPLAY) if isinstance(x,datetime) else x or '' for x in row])
        return dict(stats,rows=list(reversed(preview)))
    if fmt not in MIME:
        raise Invalid('Dateiformat prüfen.')
    filename = download_name(d,d['zone'])
    binary=fmt=='xlsx'
    out=tempfile.TemporaryFile(dir=DB.parent,**({} if binary else dict(mode='w+',encoding='utf-8',newline='')))
    try:
        with ExitStack() as stack:
            if binary:
                book=stack.enter_context(xlsxwriter.Workbook(out,{'constant_memory':True,'tmpdir':str(DB.parent)}))
                style=Excel(book)
                number=book.add_format({'num_format':'0.0#############'})
            elif fmt=='csv':
                out.write('\ufeff')
                writer=csv.writer(out,delimiter=';')
                writer.writerow(COLUMNS)
            else:
                out.write('[')
            for i,row in enumerate(readings(d,stats)):
                if not i%10000 and shutil.disk_usage(DB.parent).free<128*1024*1024:
                    raise Invalid('Zu wenig Speicherplatz für den Export.')
                if binary:
                    pos=i%SHEET_ROWS+1
                    if pos==1:
                        sheet=book.add_worksheet('Zählerstände '+str(i//SHEET_ROWS+1))
                        sheet.freeze_panes(1,1)
                        sheet.set_row(0,24)
                        for col,width in enumerate((25,54,20,13,26,27)):
                            sheet.set_column(col,col,width)
                        sheet.write_row(0,0,COLUMNS,style.header)
                    for col,val in enumerate(row):
                        if isinstance(val,datetime):
                            sheet.write_datetime(pos,col,val,style.date)
                        elif col==2 and val and len(val.replace(',','').lstrip('-'))<=15:
                            sheet.write_number(pos,col,float(val.replace(',','.')),number)
                        elif val:
                            sheet.write_string(pos,col,val)
                    if pos==SHEET_ROWS:
                        sheet.autofilter(0,0,pos,5)
                else:
                    fields=[v.strftime(DISPLAY) if isinstance(v,datetime) else v or '' for v in row]
                    if fmt=='csv':
                        fields[3]=safe(fields[3])
                        writer.writerow(fields)
                    else:
                        out.write((',' if i else '')+json.dumps(dict(zip(COLUMNS,fields)),ensure_ascii=False))
                stats['count']+=1
            if not stats['count']:
                raise Invalid('Keine passenden Ablesungen. Übersprungene ungültige Zeilen: '+str(stats['invalid']))
            if binary and pos!=SHEET_ROWS:
                sheet.autofilter(0,0,pos,5)
            if fmt=='json':
                out.write(']')
        out.flush()
        out.seek(0)
        return out,{'X-File':filename,
                    'X-Count':str(stats['count']),'X-Invalid':str(stats['invalid'])}
    except Exception:
        out.close()
        raise


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self,body,kind='application/json',status=200,headers=None):
        stream = hasattr(body,"read")
        if not stream and not isinstance(body,bytes):
            body=json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind if kind in ('image/png',XLSX) else kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(os.fstat(body.fileno()).st_size if stream else len(body)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; object-src 'none'; base-uri 'none'")
        for k,v in (headers or {}).items():
            self.send_header(k,v)
        self.end_headers()
        if stream:
            shutil.copyfileobj(getattr(body,'buffer',body),self.wfile,262144)
        else:
            self.wfile.write(body)

    def handle_app(self):
        if self.client_address[0]!='172.30.32.2':
            return self.send_error(403)
        if self.command=='GET':
            if self.path in ("/icon.png","/logo.png"):
                return self.send(Path(self.path[1:]).read_bytes(),"image/png")
            if self.path in ('/','/ui.js'):
                return self.send(Path('index.html').read_bytes(),'text/html') if self.path=='/' else self.send(Path('ui.js').read_bytes(),'text/javascript')
            if self.path=='/init':
                entities = {s['entity_id']:s['attributes'].get('friendly_name','') for s in core('states')}
                try:
                    platforms = registry()
                except Exception as exc:
                    print('Entitätsregister nicht verfügbar', type(exc).__name__)
                    platforms = None
                return self.send(dict(platforms=platforms,zone=core('config')['time_zone'],profiles=profiles(),entities=entities))
        elif self.command=='POST' and self.headers.get('X-Export')=='1':
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=200000:
                return self.send_error(413)
            d=json.loads(self.rfile.read(n))
            zone=ZoneInfo(core('config')['time_zone'])
            if self.path=='/meter':
                if d.get('period') not in PERIODS:
                    raise Invalid('Zeitraum prüfen.')
                if not BUSY.acquire(False):
                    raise Invalid('Ein Export läuft bereits.')
                try:
                    return self.send(meter_export(dict(d,format='preview',zone=zone)))
                finally:
                    BUSY.release()
            if self.path=='/save':
                return self.send(change(d,zone))
            if self.path=='/export':
                p=next((x for x in profiles() if x['id']==d.get('id')),None)
                if not p or p['revision']!=d.get('revision'):
                    raise Invalid('Profil geändert. Bitte neu laden.')
                if not BUSY.acquire(False):
                    raise Invalid('Ein Export läuft bereits.')
                try:
                    body,headers=meter_export(dict(p,zone=zone)) if p.get('source')=='file' else export(p,zone)
                    with body:
                        return self.send(body,MIME[p['format']],headers=headers)
                finally:
                    BUSY.release()
        self.send_error(404)

    def do_GET(self):
        try:
            self.handle_app()
        except Invalid as e:
            self.send({'error':str(e)},status=400)
        except (BrokenPipeError,ConnectionResetError):
            pass
        except Exception as e:
            print('Fehler',type(e).__name__)
            self.send({'error':'Anfrage fehlgeschlagen. Home Assistant, Verlauf und App-Protokoll prüfen.'},status=502)

    do_POST=do_GET


if __name__=='__main__':
    ThreadingHTTPServer(('0.0.0.0',8099),Handler).serve_forever()
