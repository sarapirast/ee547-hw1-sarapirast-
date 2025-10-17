import re, json, time, urllib, os
import urllib.request, urllib.error
import datetime
import sys


#these are folders not files so with open doesn't work
raw="/shared/raw/" 
proc= "/shared/processed"
stat= "/shared/status"


fetch_comp = os.path.join(stat, "fetch_complete.json") #'/shared/status/fetch_complete.json'
process_comp = os.path.join(stat, "process_complete.json")


    
def time_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')

error=[]

while not os.path.exists(fetch_comp):
    time.sleep(0.25)
os.makedirs(proc, exist_ok=True)
os.makedirs(stat,exist_ok=True)


def strip_html(html_content):
    """Remove HTML tags and extract text."""
    # Remove script and style elements
    html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    
    # Extract links before removing tags
    links = re.findall(r'href=[\'"]?([^\'" >]+)', html_content, flags=re.IGNORECASE)
    # Extract images
    images = re.findall(r'src=[\'"]?([^\'" >]+)', html_content, flags=re.IGNORECASE)
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', html_content)
    
    # Clean whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text, links, images

def statistics(text,html_content):

    word=re.findall(r'\b\w+\b',text, flags= re.UNICODE) #extracts all complete words from the text string,
    # considering Unicode characters as part of words. 
    word_count = len(word)

    sen= re.sub(r'\s+',' ',text.strip()) #remove the whitespace
    sentence_count= len(re.split(r'(?<=[.!?])\s+',sen))

    para= re.findall(r'<\s*p\b',html_content,flags=re.IGNORECASE)
    paragraph_count= len(para) if para else (1 if text else 0)
    
    totav= sum(len(w) for w in word)
    avg= (totav/word_count) if word_count else 0.0
    stats= {
        "word_count":word_count,
        "sentence_count": sentence_count,
        "paragraph_count":paragraph_count,
        "avg_word_length": avg
    }
    
    return stats

def count_pages_in_proc():
    return sum(1 for n in os.listdir(proc)
               if n.startswith("page_") and n.endswith(".json") and os.path.isfile(os.path.join(proc, n)))



html_files= []
for f in os.listdir(raw): #html or htm? htm also commonly used
    if f.lower().endswith(('.html','.htm')):
        html_files.append(f)

for idx,i in enumerate(html_files,start=1):
    file_path= os.path.join(raw, i)
    try:
        with open(file_path,'r', encoding='utf-8',errors= 'ignore') as f:
            html=f.read()
    except Exception as e:
        error.append(f"error{getattr(e,'reason','')}")
        continue
    try:
        text,links,images= strip_html(html)
        stats= statistics(text,html)
        page= {
            "source_file":i,
            "text":text,
            "statistics": stats,
            "links":links,
            "images":images,
            "processed_at":time_now()
        }
        out_folder= os.path.join(proc,f'page_{idx}.json')
        with open(out_folder,'w',encoding="utf-8") as write:
            json.dump(page,write,ensure_ascii=False, indent=4)
    except Exception as e:
        error.append(f"error{getattr(e,'reason','')}")

expected = len(html_files)
for _ in range(10):  # ~1s max
    if count_pages_in_proc() >= expected:
        break
    time.sleep(0.1)







with open(process_comp, 'w',encoding='utf-8') as d:
    json.dump({"processed":time_now()},d)