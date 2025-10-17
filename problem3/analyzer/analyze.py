import re, json, time, urllib, os
import urllib.request, urllib.error
import datetime
import sys


def time_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')


analysis={}
stat= "/shared/status"
proc= "/shared/processed/"
error=[]





global_stats={}



def word_freq(all_words):
    word_frequency_analysis={}

    all_words = [w for w in all_words if w != "doc_end"]

    #Total word count
    total_words = int(len(all_words))
    word_frequency_analysis["total_words"]= total_words


    #Top 100 most frequent words (excluding stopwords)
    word_count= {}
    for w in all_words:
        lw= w.lower()
        word_count[lw] = word_count.get(lw,0)+1
    s= sorted(word_count.items(), key= lambda kv: (-kv[1], kv[0]))
    totav=0
    top_words=[]
    for w,c in s[:100]:
        freq= c/total_words if total_words else 0
        top_words.append({'word':w, 'count':c, 'frequency':freq})
    word_frequency_analysis["top_100_words"]= top_words

    #Unique word count
    unique= int(len(set(all_words)))
    word_frequency_analysis["unique_words"]= unique

    #Average word length
    for w in all_words:
        totav+=len(w)
    totav= totav/total_words if total_words else 0.0

    word_frequency_analysis["Average_word_length"]= totav

    return word_frequency_analysis


def trigram(all_words,top=10):
    trigram_count={}
    for i in range(len(all_words)-2):
        if all_words[i]== "doc_end" or all_words[i+1]=="doc_end" or all_words[i+2]=="doc_end":
            continue
        trigram= all_words[i]+" "+all_words[i+1]+" "+all_words[i+2]
        trigram_count[trigram]= trigram_count.get(trigram,0)+1
    s=sorted(trigram_count.items(), key=lambda x:-x[1])
    top_tri= []
    for trigram, c in s[:top]:
        top_tri.append({
            "trigram":trigram,
            "count":c 
        })
    return top_tri

    



def bigrams(all_words,top=10):
    bigram_count={}
    for i in range(len(all_words)-1):
        if all_words[i]== "doc_end" or all_words[i+1]=="doc_end":
            continue
        bigram= all_words[i]+" "+ all_words[i+1]
        bigram_count[bigram]= bigram_count.get(bigram,0)+1
    s= sorted(bigram_count.items(), key=lambda x:-x[1])
    top_big=[]    
    for bigram, c in s[:top]:
        top_big.append({
            "bigram":bigram,
            "count":c
        })

    return top_big

def jaccard_similarity(doc1_words, doc2_words):
    """Calculate Jaccard similarity between two documents."""
    set1 = set(doc1_words)
    set2 = set(doc2_words)
    intersection = set1.intersection(set2)
    union = set1.union(set2)
    return len(intersection) / len(union) if union else 0.0



def sentence_an(all_sent): 
    sentences= all_sent  
    total_sentences= len(sentences)

    #safety
    if total_sentences ==0:
        sentence_analysis=0.0
        return sentence_analysis

    #Average words per sentence
    sum_of_words=0
    for sentence in sentences:
        count = 0
        for word in sentence.split():
            word = re.sub(r'[^\w-]','',word,flags=re.UNICODE)
            if word and word != "doc_end":
                count +=1
        sum_of_words+= count
    av_w_sent= sum_of_words/float(total_sentences)
    sentence_analysis= av_w_sent


    return sentence_analysis



os.makedirs(stat,exist_ok=True)
process_comp = os.path.join(stat, "process_complete.json")
while not os.path.exists(process_comp):
    time.sleep(0.25)



files= []
all_words=[]
all_sent=[]
for i in os.listdir(proc):
        file_path= os.path.join(proc, i)
        if i.endswith(".json"):
            try:
                with open(file_path,'r', encoding='utf-8',errors= 'ignore') as f:
                    data=json.load(f)
                    files.append(data)
            except Exception as e:
                error.append(f"error in {i}:{e}")


doc_words=[]
doc_names=[]
count= 0

for doc in files:
    count+=1
    text= doc["text"]
    doc_names.append(doc.get("source_file",f"page_{count}.json"))
    words=[]
    #Total sentence count (split on ‘.’, ‘!’, ‘?’)
    sentence_end= re.split(r'(?<=[.!?])\s+',text)
    sentence_end= [p for p in sentence_end if p.strip()]
    if text.strip() and len(sentence_end)==0:
        sentence_end=[text]
    for i in sentence_end:
            all_sent.append(i)
    for w in text.split():
        w= re.sub(r'[^\w-]','',w,flags=re.UNICODE)
        if w:
            words.append(w.lower())
    doc_words.append(words)
    all_words += words + ["doc_end"]


doc_sim=[]
for i in range(len(doc_words)):
    for j in range(i+1, len(doc_words)):
        s= jaccard_similarity(doc_words[i],doc_words[j])
        doc_sim.append({
            'doc1':doc_names[i],
            'doc2':doc_names[j],
            'similarity':s
        })


word_an= word_freq(all_words)
sent= sentence_an(all_sent)

analysis={'processing_timestamp': time_now(),
          'documents_processed':count,
          'total_words': word_an['total_words'],
          'unique_words':word_an['unique_words'],
          'top_100_words':word_an['top_100_words'],
          'document_similarity':doc_sim,
          'top_bigrams':bigrams(all_words),
          'top_trigrams':trigram(all_words),
          'readability':{
            'avg_sentence_length':sent,
            'avg_word_length':word_an['Average_word_length'],
            'complexity_score': sent * word_an['Average_word_length'] ##got from chatgpt wasn't sure what the complexity meant exactly
          }
          }
            


an_fold= '/shared/analysis'
os.makedirs(an_fold,exist_ok=True)
an = os.path.join(an_fold, "final_report.json")
with open(an,'w', encoding='utf-8') as f:
    json.dump(analysis,f,ensure_ascii=False, indent=4)


