import urllib.request
import urllib.error
import sys, json, time, datetime, os, re


#try can be used if you don't know if error or not
#datetime.fromisoformat() directly supports parsing
#  ISO 8601 strings with the 'Z' suffix.
if len(sys.argv) !=3:
      sys.exit(1) #diff numbers to know which error
input_file= sys.argv[1]
output_dir= sys.argv[2]

if not os.path.isfile(input_file):
      print(f"error:{input_file}",file=sys.stderr)
      sys.exit(2)
if not os.path.isdir(output_dir):
      print(f"error:{output_dir}",file=sys.stderr)
      sys.exit(3)

responses = []
summary=[]
stat_code = {}
error= []
with open(input_file, "r") as inp:
      start_time= datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
      successful_requests, failed_requests = 0,0
      average_time,total_bytes_downloaded= 0,0
      for line in inp:
            url = line.strip()
            t= time.perf_counter()
            rec= {
                  "url":url,
                  "status_code":None,
                  "response_time_ms":None,
                  "content_length":0,
                  "word_count": None,
                  "timestamp": datetime.datetime.now(datetime.timezone.utc)
                  .isoformat(timespec='milliseconds').replace('+00:00','Z'),
                  "error": None
                  }
            try:
                  with urllib.request.urlopen(url,timeout=10) as u:
                        rec["status_code"]= getattr(u,'status',None) or u.getcode() 
                        body = u.read()
                        typ= u.headers.get_content_type()
                        if "text" in typ:
                              # rec["word_count"]= len(body.decode("utf-8",errors="ignore").split())
                              text= body.decode("utf-8",errors="ignore")
                              rec["word_count"]= len(re.findall(r"[A-Za-z0-9]+",text))
                        rec["content_length"]= len(body)
            except urllib.error.HTTPError as e:
                  rec["status_code"]=e.code
                  rec["error"]= str(e.reason)
                  ts= datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
                  error.append(f"{ts} {url}:{(e.reason)}")
            except urllib.error.URLError as e:
                  ##urlerror no status code?
                  rec["error"]=str(e.reason)
                  ts= datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
                  error.append(f"{ts} {url}:{(e.reason)}")
            finally:
                  rec["response_time_ms"]= (time.perf_counter()-t) *1000 #time in ms
            responses.append(rec)
            if rec["error"] is not None:
                  failed_requests+=1
            elif rec["status_code"] is not None and 200<= rec["status_code"] <300: #2XX successful codes
                  successful_requests+= 1
            else:
                  failed_requests+=1
            k = str(rec["status_code"])
            if k in stat_code:
                  stat_code[k]+=1
            else:
                  stat_code[k]=1
            total_bytes_downloaded += rec["content_length"]
            average_time += rec["response_time_ms"]
      total_urls= len(responses)
      average_response_time= average_time/total_urls
      end_time= datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')

      summary= {
            "total_urls": total_urls,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "average_response_time_ms": average_response_time,
            "total_bytes_downloaded": total_bytes_downloaded,
            "status_code_distribution": stat_code,
            "processing_start": start_time,
            "processing_end": end_time
      }

out_res= os.path.join(output_dir, "responses.json")
out_sum= os.path.join(output_dir,"summary.json")
out_err= os.path.join(output_dir,"error.log")
with open(out_res,"w") as file:
      json.dump(responses,file,indent=4)
with open(out_sum,"w") as file:
      json.dump(summary,file,indent=4)
with open(out_err,"w") as file:
      file.write("\n".join(error))


