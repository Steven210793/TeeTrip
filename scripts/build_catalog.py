"""Build independent open-data layers for static offline-friendly lookup."""
import csv, json, zipfile, re, math, collections, gzip, pathlib, sys
root=pathlib.Path(__file__).resolve().parents[1]
out=root/'data'; out.mkdir(exist_ok=True)
def write(path,obj):
    data=json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(data)
def compact(s):return re.sub(r'\s+',' ',str(s or '')).strip()
def coords(lat,lon):
    try:
        lat,lon=round(float(lat),5),round(float(lon),5)
        return (lat,lon) if 41<=lat<=52 and -6<=lon<=10 else None
    except: return None
def sourceurl(s):
    m=re.search(r'https?://[^\s|#]+',s or '')
    return m.group(0) if m else ''
def norm(s):return compact(s).casefold()
def cell(lat,lon):return f'{math.floor(lat/2)*2}_{math.floor(lon/2)*2}'
layers=collections.defaultdict(list); seen=set()
def add(layer,cat,name,lat,lon,city='',address='',kind='',url='',phone='',source='',date='',ref='',desc=''):
    p=coords(lat,lon); name=compact(name)
    if not p or not name:return
    key=(layer,cat,norm(name),round(p[0],4),round(p[1],4))
    if key in seen:return
    seen.add(key)
    layers[(layer,cell(*p))].append([cat,name,*p,compact(city),compact(address),kind,url,phone,source,date,ref,compact(desc)[:120]])
cities=json.load(open('/tmp/tee-communes.json'))
cityrows=[]
for r in cities:
    if r.get('centre'):
        lon,lat=r['centre']['coordinates']
        if coords(lat,lon):cityrows.append([r['nom'],r['codeDepartement'],round(lat,5),round(lon,5),r.get('population',0)])
write(out/'cities.json',cityrows)
for r in csv.DictReader(open(root.parent/'golfs-france-18-trous-sources-v2.csv',encoding='utf-8-sig')):
    add('golf','golf',r['name'],r['latitude'],r['longitude'],kind='18 trous',url=r['url'],source=r['source'],desc=r['details'])
with zipfile.ZipFile('/tmp/tee-banco.zip') as z:
    import io
    for r in csv.DictReader(io.TextIOWrapper(z.open('data.csv'),encoding='utf-8'),delimiter=';'):
        typ=r['type'];name=r['name'] or r['brand']
        if typ in ['restaurant','fast_food','cafe','bar','pub','biergarten','ice_cream','food_court']:
            add('osm','resto',name,r['Y'],r['X'],r['com_nom'],r['address'],{'restaurant':'Restaurant','fast_food':'Restauration rapide','cafe':'Café','bar':'Bar','pub':'Pub'}.get(typ,typ),r['website'],r['phone'],'OpenStreetMap / BANCO',r['last_update'],r['osm_id'])
        elif typ in ['hotel','guest_house','hostel','motel','apartment','chalet']:
            add('osm','stay',name,r['Y'],r['X'],r['com_nom'],r['address'],'Hôtel' if typ=='hotel' else 'Hébergement',r['website'],r['phone'],'OpenStreetMap / BANCO',r['last_update'],r['osm_id'])
        elif typ in ['golf','golf_course'] or (typ in ['sports','sport'] and 'golf' in norm(name)):
            add('osm','activity',name,r['Y'],r['X'],r['com_nom'],r['address'],'Golf / boutique',r['website'],r['phone'],'OpenStreetMap / BANCO',r['last_update'],r['osm_id'])
with open('/tmp/tee-tour.csv',encoding='utf-8') as f:
    for r in csv.DictReader(f):
        ty=set(x.split('#')[-1].split('/')[-1] for x in (r['Categories_de_POI'] or '').split('|'))
        name=r['Nom_du_POI']; city=(r['Code_postal_et_commune'] or '').replace('#',' ')
        cat=kind=None
        if ty&{'Hotel','HotelTrade','Camping','CampingAndCaravanning','Guesthouse','RentalAccommodation','SelfCateringAccommodation','CollectiveAccommodation','BedAndBreakfast'}:
            cat='stay';kind='Hôtel' if 'Hotel' in ty or 'HotelTrade' in ty else 'Camping' if ty&{'Camping','CampingAndCaravanning'} else 'Location saisonnière' if ty&{'RentalAccommodation','SelfCateringAccommodation'} else 'Chambre d’hôtes'
        elif ty&{'Restaurant','FoodEstablishment','CafeOrCoffeeShop','BarOrPub','FastFoodRestaurant'}:
            cat='resto';kind='Café' if ty&{'CafeOrCoffeeShop','CafeOrTeahouse'} else 'Bar' if 'BarOrPub' in ty and 'Restaurant' not in ty else 'Restaurant'
        elif ty&{'CulturalSite','Museum','NaturalHeritage','SportsAndLeisurePlace','ActivityProvider','TastingProvider','Visit','RemarkableBuilding','LeisureSportActivityProvider','Vineyard','WineCellar','GolfCourse'} and not ty&{'Product','AccommodationProduct'}:
            cat='activity';kind='Golf / practice' if 'golf' in norm(name) else 'Vignoble / dégustation' if 'TastingProvider' in ty else 'Musée' if 'Museum' in ty else 'Visite / activité'
        if cat:
            add('tour',cat,name,r['Latitude'],r['Longitude'],city,r['Adresse_postale'],kind,sourceurl(r['Contacts_du_POI']),'','DATAtourisme · '+compact(r['Createur_de_la_donnee']),r['Date_de_mise_a_jour'],r['URI_ID_du_POI'])
# Maintain independent Atout France layer for hotels without a verified coordinate (city-centre only, never pinned).
atout=[]
for r in csv.DictReader(open('/tmp/tee-atout.csv',encoding='utf-8-sig'),delimiter=';'):
    if not r['NOM COMMERCIAL']:continue
    atout.append([r['NOM COMMERCIAL'],r['COMMUNE'],r['CODE POSTAL'],r['ADRESSE'],r['TYPOLOGIE ÉTABLISSEMENT'],r['SITE INTERNET'],r['CLASSEMENT'],r['DATE DE CLASSEMENT']])
# Compress records and split by source and grid. Separate databases; ODbL attribution preserved.
manifest={}
for (layer,key),rows in sorted(layers.items()):
    path=f'{layer}-{key}.json.gz'
    data=json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()
    (out/path).write_bytes(gzip.compress(data,compresslevel=9,mtime=0))
    manifest.setdefault(key,[]).append([path,len(rows),layer])
write(out/'index.json',manifest)
(out/'atout.json.gz').write_bytes(gzip.compress(json.dumps(atout,ensure_ascii=False,separators=(',',':')).encode(),compresslevel=9,mtime=0))
print('COUNTS',collections.Counter({k:sum(len(v) for (a,b),v in layers.items() if a==k) for k in ['golf','osm','tour']}),'ATOUT',len(atout),'FILES',len(list(out.iterdir())))
