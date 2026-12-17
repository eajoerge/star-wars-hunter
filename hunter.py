"""Hourly eBay UK vintage Star Wars discovery. Uses official Browse API."""
import os, json, time, re, base64, smtplib, html
from pathlib import Path
from datetime import datetime, timezone
from email.message import EmailMessage
import requests

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'docs'; DATA.mkdir(exist_ok=True)
STATE=DATA/'state.json'; OUTPUT=DATA/'listings.json'
# Separate searches catch errors and vague titles, not just well-labelled collectibles.
QUERIES=[
 'star wars vintage', 'starwars vintage', 'star war figures', 'star wras',
 'kenner star wars', 'kener star wars', 'kennar figures',
 'palitoy star wars', 'pallitoy', 'palitoys', 'meccano star wars',
 'bobba fett', 'boba fet', 'chewbaca', 'chewbacka', 'skywaker',
 'darth vadar', 'dark vader', 'vinyl cape jawa', 'blue snaggletooth',
 'last 17 star wars', 'tri logo star wars', '12 back star wars',
 'old space toys figures', '1970s space figures', '1980s space toy lot',
 'old toy figures job lot', 'vintage space robot toy',
 'star wars diecast', 'star wars playset', 'star wars cardback',
 'star wars cereal', 'star wars promotional vintage', 'star wars 1977'
]
GOOD=re.compile(r'(?i)(star\s*w(?:ars?|ras)|ken+er|pal+itoy|meccano|skywalk|chewba|vader|vadar|fett|jawa|snaggletooth|r2.?d2|c.?3po|tie fighter|x.?wing|millennium falcon|197[7-9]|198[0-5]|old space|vintage space|space robot)')
BAD=re.compile(r'(?i)(funko|lego|black series|modern|repro(?:duction)?|replica|custom|3d print|199[0-9]|20[0-2][0-9])')
RARE=re.compile(r'(?i)(vinyl cape|blue snaggletooth|yak face|last 17|12.?back|palitoy death star|double telescop|prototype|first shot|early bird|meccano|tri.?logo)')

def read(path, fallback):
 try: return json.loads(path.read_text())
 except (OSError, ValueError): return fallback

def token():
 cid=os.environ['EBAY_CLIENT_ID']; secret=os.environ['EBAY_CLIENT_SECRET']
 auth=base64.b64encode(f'{cid}:{secret}'.encode()).decode()
 r=requests.post('https://api.ebay.com/identity/v1/oauth2/token',headers={'Authorization':'Basic '+auth,'Content-Type':'application/x-www-form-urlencoded'},data={'grant_type':'client_credentials','scope':'https://api.ebay.com/oauth/api_scope'},timeout=25)
 r.raise_for_status(); return r.json()['access_token']

def search(q, access):
 r=requests.get('https://api.ebay.com/buy/browse/v1/item_summary/search',headers={'Authorization':'Bearer '+access,'X-EBAY-C-MARKETPLACE-ID':'EBAY_GB'},params={'q':q,'limit':100,'sort':'newlyListed','filter':'buyingOptions:{AUCTION|FIXED_PRICE}'},timeout=30)
 if r.status_code!=200: print('Search failed',q,r.status_code,r.text[:180]); return []
 return r.json().get('itemSummaries',[])

def rank(item):
 title=item.get('title',''); score=0
 if RARE.search(title): score+=5
 if re.search(r'(?i)(kenner|palitoy|197[7-9]|198[0-5]|vintage|original)',title): score+=2
 if re.search(r'(?i)(job lot|bundle|attic|unknown|old toys|spares)',title): score+=2
 if re.search(r'(?i)(star wras|pallitoy|chewbaca|bobba|vadar|skywaker)',title): score+=3
 if BAD.search(title): score-=5
 return score

def notify(items):
 required=['SMTP_HOST','SMTP_PORT','SMTP_USER','SMTP_PASSWORD']
 if not all(os.getenv(k) for k in required):
  print('SMTP secrets absent; dashboard updated but email skipped'); return False
 msg=EmailMessage(); msg['Subject']=f'Star Wars Hunter: {len(items)} new finds'; msg['From']=os.environ['SMTP_USER']; msg['To']=os.getenv('ALERT_TO','espen.jorgensen@lyse.net')
 lines=['New eBay UK listings (possible vintage finds; authenticity not verified):','']
 for i in items[:30]: lines += [f"{i['title']} | GBP {i['price']} | score {i['score']}",i['url'],'']
 if len(items)>30: lines.append(f'Plus {len(items)-30} additional finds on your dashboard.')
 msg.set_content('\n'.join(lines))
 port=int(os.environ['SMTP_PORT'])
 if port==465:
  with smtplib.SMTP_SSL(os.environ['SMTP_HOST'],port,timeout=30) as s: s.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD']); s.send_message(msg)
 else:
  with smtplib.SMTP(os.environ['SMTP_HOST'],port,timeout=30) as s:
   s.starttls(); s.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD']); s.send_message(msg)
 return True

def main():
 access=token(); state=read(STATE,{'seen':[]}); seen=set(state.get('seen',[]))
 existing=read(OUTPUT,{'items':[]}).get('items',[])
 byid={x['id']:x for x in existing}; discovered=[]; successful=0
 for q in QUERIES:
  try: results=search(q,access); successful+=1
  except requests.RequestException as e: print('Error',q,str(e)); continue
  for x in results:
   title=x.get('title',''); key=x.get('itemId'); url=x.get('itemWebUrl')
   if not key or not url or not GOOD.search(title): continue
   score=rank(x)
   if score<0: continue
   price=x.get('price',{}); currency=price.get('currency','GBP')
   item={'id':key,'title':title,'url':url,'image':x.get('image',{}).get('imageUrl',''), 'price':price.get('value','?'),'currency':currency,'score':score,'first_seen':byid.get(key,{}).get('first_seen',datetime.now(timezone.utc).isoformat()),'seller':x.get('seller',{}).get('username',''),'type':', '.join(x.get('buyingOptions',[]))}
   if key not in seen: discovered.append(item)
   byid[key]=item
  time.sleep(.15)
 if not successful: raise RuntimeError('No searches succeeded; preserving previous data')
 ordered=sorted(byid.values(),key=lambda x:x['first_seen'],reverse=True)[:1500]
 # Only mark items seen after a successful notification, when SMTP is configured.
 if discovered:
  new=list({i['id']:i for i in discovered}.values()); new.sort(key=lambda x:(x['score'],x['first_seen']),reverse=True)
  sent=notify(new)
  if sent or not all(os.getenv(k) for k in ['SMTP_HOST','SMTP_PORT','SMTP_USER','SMTP_PASSWORD']):
   seen.update(i['id'] for i in new)
 else: print('No new finds')
 OUTPUT.write_text(json.dumps({'updated':datetime.now(timezone.utc).isoformat(),'items':ordered},indent=2))
 STATE.write_text(json.dumps({'seen':list(seen)[-10000:]},indent=2))
 print('Saved',len(ordered),'listings; new',len(discovered))

if __name__=='__main__': main()
