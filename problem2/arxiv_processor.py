import sys, json, time, datetime, os, re
import xml.etree.ElementTree as ET
import urllib.parse, urllib.error, urllib.request


STOPWORDS = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
             'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during',
             'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had',
             'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might',
             'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it',
             'we', 'they', 'what', 'which', 'who', 'when', 'where', 'why', 'how',
             'all', 'each', 'every', 'both', 'few', 'more', 'most', 'other', 'some',
             'such', 'as', 'also', 'very', 'too', 'only', 'so', 'than', 'not'}


base_url= "http://export.arxiv.org/api/query"
ns= {'atom': 'http://www.w3.org/2005/Atom'}
start_index= 0
processing=[]

def time_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')




if len(sys.argv)!=4:
    sys.exit(1)

query_string= str(sys.argv[1])

out_dir= sys.argv[3]

try:
    max_fetch= int(sys.argv[2])
except (ValueError,TypeError):
    sys.exit(1)

if not (1 <= max_fetch<=100):
    sys.exit(1)

if not os.path.isdir(out_dir):
      processing.append(f"[{time_now()}] error:{out_dir}")
      sys.exit(2)

out_paper= os.path.join(out_dir, "papers.json")
out_corp= os.path.join(out_dir,"corpus_analysis.json")
out_proc= os.path.join(out_dir,"processing.log")


def query(search_query,start_index, max_results):
    params= {"search_query":search_query,
            "start": start_index,
            "max_results": max_results
            } 
    url= f"{base_url}?{urllib.parse.urlencode(params)}" #properly URL-encodes special characters in both keys and values, making them safe for inclusion in a URL. 
    processing.append(f"[{time_now()}] Starting ArXiv query: [{search_query.strip()}]")
    attempt=0
    while attempt<3:
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                xml_content= response.read()
                return xml_content
        except urllib.error.HTTPError as e: #http error
            if getattr(e,"code",None)==429:
                attempt +=1
                processing.append(f"[{time_now()}] Error HTTP 429")
                time.sleep(3)
                continue
            processing.append(f"[{time_now()}] Error HTTPError {getattr(e,'code','')} at {url}: {getattr(e,'reason','')}") ##chatgpt for this line
            with open(out_proc,"w",encoding="utf-8") as file:
                file.write("\n".join(processing))
            sys.exit(1)
        except urllib.error.URLError as e: #network error
            processing.append(f"[{time_now()}] Error URLError at {url}: {getattr(e,'reason','')}")
            with open(out_proc,"w",encoding="utf-8") as file:
                file.write("\n".join(processing))
            sys.exit(1)
    processing.append(f"[{time_now()}] Error HTTP 429 after 3 attempts.") #rate lim
    with open(out_proc,"w") as file:
      file.write("\n".join(processing))
    sys.exit(1)

def parse(xml_content):
    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as e:
        processing.append(f"[{time_now()}] Error XML ParseError: {e}")
        return[]
    papers=[]

    for entry in root.findall('atom:entry',ns):
        missing = []
        paper = {}

        #Paper ID (from the <id> tag, extract just the ID portion after the last ‘/’)
        id_elem = entry.find('atom:id',ns)
        if id_elem is not None and id_elem.text:
            full_id = id_elem.text
            paper['arxiv_id'] = full_id.split('/')[-1] #extract just the ID portion after the last ‘/’
        else:
            missing.append("arxiv_id")
        #Title (from <title>)
        title_elem = entry.find('atom:title',ns)
        if title_elem is not None and title_elem.text:
            paper['title'] = ' '.join(title_elem.text.split())
        else:
            missing.append("title")
        #Authors (from all <author><name> tags)
        authors = []
        for author in entry.findall('atom:author',ns):
            name_elem = author.find('atom:name',ns)
            if name_elem is not None and name_elem.text:
                authors.append(name_elem.text)
        if not authors:
            missing.append("authors")
        paper['authors'] = authors
        
        #Abstract (from <summary>)
        abstract= entry.find('atom:summary',ns)
        if abstract is not None and abstract.text:
            paper['abstract'] = abstract.text.strip()
        else:
            missing.append("abstract")
        
        #Categories (from all <category> tags’ term attribute)
        cat= []
        for cats in entry.findall('atom:category',ns):
            cat_elem= cats.get('term') #find wont work for this
            if cat_elem:
                cat.append(cat_elem)
        if not cat:
            missing.append("categories")
        paper['categories'] = cat
        
        #Published date (from <published>)
        pub = entry.find('atom:published',ns)
        if pub is not None and pub.text:
            paper['published'] = pub.text.strip()
        else:
            missing.append("published")

        
        #Updated date (from <updated>)
        update= entry.find('atom:updated',ns)
        if update is not None and update.text:
            paper['updated'] = update.text.strip()
        else:
            missing.append("updated")



        if missing:
            processing.append(f"[{time_now()}] warning missing: {missing}, paper skipped.")
            continue
        else:
            stats= abstract_stats(
            word_frequency_an(paper["abstract"]),
            sentence_an(paper['abstract']),
            technical_ext(paper['abstract'])
            )
            paper["abstract_stats"]= stats
            papers.append(paper)
    processing.append(f"[{time_now()}] Fetched [{len(papers)}] results from ArXiv API")
    return papers

def word_frequency_an(abstract):
    word_frequency_analysis={}

    words=[]
    for w in abstract.split():
        w= re.sub(r'[^\w-]','',w,flags=re.UNICODE) #to make sure not to include punc?
        if w:
            words.append(w)
    #Total word count
    total_words = int(len(words))
    word_frequency_analysis["total_words"]= total_words

    #Unique word count
    u= {x.lower() for x in words if x.lower() not in STOPWORDS} 
    unique= int(len(u))
    word_frequency_analysis["unique_words"]= unique

    #Top 20 most frequent words (excluding stopwords)
    word_count= {}
    for w in words:
        lw= w.lower()
        if lw in STOPWORDS:
            continue
        word_count[lw] = word_count.get(lw,0)+1
    s= sorted(word_count.items(), key= lambda kv: (-kv[1], kv[0]))
    totav=0
    top_words=[]
    for w,c in s[:20]:
        top_words.append({'word':w, 'frequency':c})
    word_frequency_analysis["Top_20_most_frequent_words"]= top_words


    #Average word length
    for w in words:
        totav+=len(w)
    totav= totav/total_words if total_words else 0.0

    word_frequency_analysis["Average_word_length"]= totav

    return word_frequency_analysis

def sentence_an(abstract):
    sentence_analysis={}
    sentences=[]

    #Total sentence count (split on ‘.’, ‘!’, ‘?’)
    sentence_end= re.split(r'(?<=[.!?])\s+',abstract)
    for i in sentence_end:
        if i:
            sentences.append(i)   
    total_sentences= len(sentences)
    sentence_analysis["total_sentences"]= total_sentences

    #safety
    if total_sentences ==0:
        sentence_analysis['avg_words_per_sentence']=0.0
        sentence_analysis['longest_word']=("",0)
        sentence_analysis['shortest_word']=("",0)
        return sentence_analysis

    #Average words per sentence
    sum_of_words=0
    sentence_size= {}
    for sentence in sentences:
        count = 0
        for word in sentence.split():
            word = re.sub(r'[^\w-]','',word,flags=re.UNICODE)
            if word:
                count +=1
        sentence_size[sentence]= count
        sum_of_words+= count
    av_w_sent= sum_of_words/len(sentences)
    sentence_analysis["avg_words_per_sentence"]= av_w_sent


    #Longest sentence (by word count)
    sentence_size= sorted(sentence_size.items(), key= lambda kv: (-kv[1], kv[0]))
    longest= sentence_size[0]
    sentence_analysis["longest_word"]=longest

    #Shortest sentence (by word count)
    shortest= sentence_size[-1]
    sentence_analysis["shortest_word"]=shortest

    return sentence_analysis

def technical_ext(abstract):
    technical_extraction={}
    words_in_abstract= abstract.split()
    upper=set()
    number=set()
    hyphen=set()

    for word in words_in_abstract:
            word= re.sub(r'[^\w-]','',word,flags=re.UNICODE)
            if not word:
                continue
            #Extract all words containing uppercase letters (e.g., “LSTM”, “GPU”)
            if any(c.isupper() for c in word):
                upper.add(word)

            #Extract all words containing numbers (e.g., “3D”, “ResNet50”)
            if any(c.isdigit() for c in word):
                number.add(word)

            #Extract all hyphenated terms (e.g., “state-of-the-art”, “pre-trained”)
            if '-' in word:
                hyphen.add(word)

    technical_extraction["uppercase_terms"]= list(upper)
    technical_extraction["numeric_terms"]= list(number)
    technical_extraction["hyphenated_terms"]= list(hyphen)


    return technical_extraction

def abstract_stats(word,sentence,technical):
    abstract={
            "total_words":word["total_words"],
            "unique_words":word["unique_words"],
            "total_sentences":sentence["total_sentences"],
            "avg_words_per_sentence":sentence["avg_words_per_sentence"],
            "avg_word_length":word["Average_word_length"]
            }
    return abstract

def corpus(papers,start_time):
    corp={}
    cat,t,tech={},{},{}
    freq,doc_cont={},{}
    top_50_words=[]
    up,num,hyp,glob_words= set(),set(),set(),set()
    count,abscount,wordcount=0,0,0
    lengths=[]
    for p in papers:
        processing.append(f"[{time_now()}] Processing paper: [{p['arxiv_id']}]")
        count+=1 #papers_processed
        if p['abstract'] is not None:
            abscount+=1 #total_abstracts
            seen_doc=set()
            words=[]
            for w in p['abstract'].split():
                w = re.sub(r'[^\w-]','',w,flags=re.UNICODE)
                if w:
                    words.append(w)
            wordcount+= p['abstract_stats']['total_words'] #total_words
            lengths.append(len(words))

            for w in words:
                lw = w.lower()
                if lw and lw not in STOPWORDS:
                    freq[lw]= freq.get(lw,0)+1
                    seen_doc.add(lw)
                    glob_words.add(lw) #unique_words_global
            for term in seen_doc:
                doc_cont[term]=doc_cont.get(term,0)+1
            t= technical_ext(p['abstract'])
            up.update(t["uppercase_terms"])
            num.update(t["numeric_terms"])
            hyp.update(t["hyphenated_terms"])

        for c in p.get('categories',[]): #category_distribution
            cat[c]=cat.get(c,0)+1
    avg_abs_length= (wordcount/abscount) if abscount else 0.0 #avg_abstract_length
    
    s= sorted(freq.items(), key= lambda kv: (-kv[1], kv[0]))
    for w,c in s[:50]:
        top_50_words.append({'word':w, 'frequency':c, 'documents':doc_cont.get(w,0)})
    tech = {
        "uppercase_terms":list(up),
        "numeric_terms":list(num),
        "hyphenated_terms":list(hyp)
    }
    corp={'query':query_string,
          'papers_processed': count,
          'processing_timestamp':time_now(),
          'corpus_stats': {
                "total_abstracts": abscount,
                "total_words": wordcount,
                "unique_words_global": len(glob_words),
                "avg_abstract_length": avg_abs_length,
                "longest_abstract_words": max(lengths) if lengths else 0,
                "shortest_abstract_words": min(lengths) if lengths else 0
          },
           'top_50_words': top_50_words,
          'technical_terms':tech,
          'category_distribution': cat
        }
    elapsed= time.perf_counter()-start_time
    processing.append(f"[{time_now()}] Completed processing: [{len(papers)}] papers in [{elapsed:.2f}] seconds")
    
    print(processing)

    return(corp)


t0=time.perf_counter()



pap= parse(query(query_string,start_index=0,max_results=max_fetch))
corpu= corpus(pap,start_time=t0)



with open(out_paper,"w",encoding="utf-8") as file:
      json.dump(pap,file,indent=4)
with open(out_corp,"w",encoding="utf-8") as file:
      json.dump(corpu,file,indent=4)
with open(out_proc,"w",encoding="utf-8") as file:
      file.write("\n".join(processing))




