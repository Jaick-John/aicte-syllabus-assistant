"""Trial questions used while building, so they are NOT the scored test. Run: python eval/trial_questions.py [keyword|hybrid]"""
import sys,re,time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent.parent)); sys.stdout.reconfigure(encoding='utf-8')
from assistant import Assistant
D=[("What is the total number of credits in semester III?",r"27\.5"),
("List all the courses in semester IV with their credits.",r"(?s)Large Datasets.*Engineering Economics"),
("Which course has the code PC208?","Machine Learning"),
("What weightage does the end semester exam have for theory courses?","60"),
("How long is the summer internship after semester VI?","3 to 4"),
("How many professional elective courses are there and what are their total credits?",r"18"),
("Compare the credits of Physics-I and Machine Learning.",r"(?s)5\.5.*3"),
("Which programming language is taught in Programming for Problem Solving?",r"\bC\b"),
("Who wrote 'Hadoop: The Definitive Guide', a textbook in the curriculum?","White"),
("What grade does a student with 85 marks get?","AB"),
("How many weeks is the student induction program?",r"(?i)three|3"),
("Which semester has the most credits?",r"III\b.*27\.5|27\.5.*III\b"),
("What are the textbooks for Data and Internet Security?","Stallings"),
("How many credits is Project II worth?","7"),
("How many credits are allotted to basic science courses?","23"),
("In which semester is Operating Systems taught?","VI"),
("What is the minimum attendance percentage required to sit the exam?",None),
("What are the credits for the Blockchain Technology core course?",None),
("What salary do graduates of this programme earn?",None),
("Which professor teaches Machine Learning?",None),
("What is the admission cutoff rank for this programme?",None),
("What is the course code for Generative AI and Prompt Engineering?",None)]
a=Assistant()
for mode in sys.argv[1:] or ['hybrid']:
    ok=0; T=[]
    for q,want in D:
        t=time.time(); r=a.ask(q,mode); T.append(time.time()-t)
        good=r['refused'] if want is None else bool(re.search(want,r['answer'])) and not r['refused']
        ok+=good
        if not good: print(f"[{mode}] MISS {q}\n   -> {r['answer'][:400]!r}\n   pages",[(s['page'],s['course'][:22]) for s in r['sources']])
    print(f"== {mode}: {ok}/{len(D)}, avg {sum(T)/len(T):.1f}s max {max(T):.1f}s")
