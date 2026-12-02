"""Rebuild the English defense deck from the checked-in assets and measurements.
Requires python-pptx only for deck generation; the web app itself needs no packages.
"""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_THEME_COLOR
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]; A=ROOT/'web/assets'; R=ROOT/'reports'; OUT=ROOT/'defense'
P=Presentation();P.slide_width=Inches(13.333);P.slide_height=Inches(7.5)
P.core_properties.title='Krokant — Smart Scooter Rebalancing';P.core_properties.subject='Intro to AI hackathon defense';P.core_properties.author='Krokant team (draft)'
PAPER='F3F1E9';INK='202222';RED='A64A3F';GRAY='636967';WHITE='F7F6F0';MUTED='B5B8B0';OLIVE='A9AD78';DARK='292D2D';FONT='Arial'
def color(x):return RGBColor.from_string(x)
def rect(s,x,y,w,h,fill):
 sh=s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=color(fill);sh.line.fill.background();return sh
def txt(s,t,x,y,w,h,size=24,bold=False,fg=INK,align=None,font=FONT):
 sh=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=sh.text_frame;tf.clear();tf.word_wrap=True;tf.margin_left=tf.margin_right=Pt(0);tf.margin_top=tf.margin_bottom=Pt(0)
 for i,line in enumerate(t.split('\n')):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name=font;p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=color(fg);p.space_after=Pt(3)
  if align:p.alignment=align
 return sh
def img(s,path,x,y,w,h=None):
 if h is None:return s.shapes.add_picture(str(path),Inches(x),Inches(y),width=Inches(w))
 return s.shapes.add_picture(str(path),Inches(x),Inches(y),width=Inches(w),height=Inches(h))
def base(num,label,dark=False):
 s=P.slides.add_slide(P.slide_layouts[6]);s.background.fill.solid();s.background.fill.fore_color.rgb=color(DARK if dark else PAPER);fg=WHITE if dark else INK
 txt(s,'KROKANT.  /  INTRO TO AI',.54,.26,6,.24,10,True,MUTED if dark else GRAY);txt(s,f'{num:02d} / 09   {label.upper()}',8.5,.26,4.27,.24,10,True,MUTED if dark else GRAY,PP_ALIGN.RIGHT);rect(s,.55,7.15,12.23,.015,GRAY if dark else 'BDBDB4');txt(s,'INNOPOLIS UNIVERSITY   /   DECEMBER 2026',.55,7.22,8,.2,9,False,MUTED if dark else GRAY);return s,fg
def note(s,t):s.notes_slide.notes_text_frame.text=t
def heading(s,title,sub=None,fg=INK):
 txt(s,title,.55,.72,12.25,.78,38,True,fg)
 if sub:txt(s,sub,.57,1.52,12.1,.42,15,False,GRAY if fg==INK else MUTED)
# 1
s,fg=base(1,'Title');rect(s,7.25,.65,6.08,6.35,DARK);img(s,A/'city.jpg',7.25,.65,6.08,2.1);txt(s,'KROKANT.',.55,1.07,6.55,1.08,64,True);txt(s,'Smart scooter\nrebalancing',.6,2.26,6.3,1.65,38,True);txt(s,'Greedy  /  Genetic Algorithm  /  A*\nDynamic road-closure response',.62,4.18,6.2,.9,19,False,GRAY);txt(s,'TEAM: [actual team name]\n[Five member names]',.62,5.63,6.3,.8,17,True);img(s,A/'van.png',7.48,2.15,5.55,2.7);txt(s,'CITY IN MOTION.',7.58,5.49,5.5,.64,29,True,WHITE);note(s,'Speaker 1 | 0:00–0:25. Introduce team and prototype; replace placeholders.')
# 2
s,fg=base(2,'Problem & brief');heading(s,'The city never stays balanced.','Scooter demand changes by time of day; vans must rebalance before the next period.');periods=[('07–10','MORNING','Homes → transit / university'),('10–17','DAYTIME','Business / shopping / parks'),('17–22','EVENING','Transit → homes / leisure'),('22–07','NIGHT','Prepare morning stock')]
for i,(a,b,c) in enumerate(periods):
 y=2.1+i*.84;txt(s,a,.6,y,1.55,.45,23,True,RED);txt(s,b,2.25,y+.02,2.05,.42,17,True);txt(s,c,4.3,y+.03,4.65,.45,17);rect(s,.58,y+.57,8.05,.012,'C1C1B8')
rect(s,9.0,2.08,.018,3.8,'B1B2AA');txt(s,'150–200',9.3,2.13,3.3,.7,36,True);txt(s,'scooters',9.35,2.86,3,.4,16,False,GRAY);txt(s,'2–5 × 10',9.3,3.55,3.4,.7,36,True);txt(s,'vans × capacity',9.35,4.27,3,.4,16,False,GRAY);txt(s,'Objective: meet every target before the deadline; minimize fleet distance.',.6,6.27,12,.55,23,True);note(s,'Speaker 1 | 0:25–1:20. Four periods; benchmark supplies current and target stock, road weights and closure events.')
# 3
s,fg=base(3,'Methodology & algorithms');heading(s,'Four algorithms. One pipeline.','Capacity-safe job encoding + A* road costs; no future closure information in plan selection.');items=[('01  GREEDY','Bᵢ = availableᵢ − targetᵢ','Choose next transfer by earliest finish; jobs contain ≤10 scooters.'),('02  GENETIC SEARCH','F = D + 10,000(P + L) + 10⁻⁵T','32 individuals · 80 generations · tournament 3 · 2 elites. Swap / relocate whole jobs; preserve a parent route.'),('03  A* PATHFINDING','f(n) = g(n) + h(n)','Minimize travel time with an admissible lower bound. Cache initial pairwise costs.'),('04  ONLINE REPLANNING','closed edge → excluded','React at event time. Finish an already-entered edge; compute new remaining path.')]
for i,(a,b,c) in enumerate(items):
 y=2.0+i*1.14;txt(s,a,.58,y,3.15,.42,17,True,RED);txt(s,b,3.75,y,5.0,.38,20,True);txt(s,c,3.77,y+.41,8.87,.64,15,False,GRAY);rect(s,.58,y+.99,12.15,.01,'C2C2B9')
note(s,'Speakers 2–3 | 1:20–3:55. Explain fixed transfer-job chromosome, tournament selection, route crossover, swap/relocate, cached fitness, admissible A* and event replay.')
# 4
s,fg=base(4,'Prototype & benchmark',True);heading(s,'Live demo + measured results','Official benchmark v2 · explicit edge_ids · seed 42 · 1,000 scenarios',fg)
# Video takes left half, poster screenshot in both PPTX and PDF.
try:s.shapes.add_movie(str(R/'demo.mp4'),Inches(.58),Inches(2.05),Inches(7.2),Inches(4.5),poster_frame_image=str(R/'replanning.png'),mime_type='video/mp4')
except Exception:img(s,R/'replanning.png',.58,2.05,7.2,4.5)
txt(s,'CONTROL: X–D closes at minute 1  /  4.9 km  /  8 min',.6,6.64,7.35,.32,12,True,MUTED);txt(s,'1000/1000',8.08,2.04,4.65,.82,39,True,WHITE);txt(s,'complete · zero evaluator errors',8.11,2.82,4.55,.37,15,False,MUTED);txt(s,'−15.95%',8.08,3.32,4.62,.92,52,True,OLIVE);txt(s,'total fleet distance vs. Greedy + A*\n101,241.45 → 85,090.22 km',8.12,4.18,4.54,.68,16,False,WHITE);txt(s,'Mean makespan: 65.71 → 66.59 min\nEasy −13.52% · Medium −17.96%\nHard −15.50% · 102 online replans',8.12,5.26,4.56,1.25,15,False,WHITE);note(s,'Speaker 3 | live demo; Speaker 4 | benchmark. Open website or click embedded video. In PDF, poster is static. All 1000 cases validated; compare both methods with explicit A* paths. Mean makespan increases slightly. 957 improve, 29 tied, 14 worsen.')
# 5
s,fg=base(5,'Team responsibilities');heading(s,'Individual impact','Suggested work allocation — replace with real names and verified contributions before submission.');roles=[('[Member 1]','Benchmark / input contract','Scenario validation, dataset and evaluator integration'),('[Member 2]','Greedy / GA','Chromosome, selection, crossover, mutation, fitness'),('[Member 3]','A* / graph','Heuristic, road costs, cache, path traces'),('[Member 4]','Simulation / testing','Event handling, capacity checks, benchmarking'),('[Member 5]','Frontend / defense','Collage UI, animation, route export, demo')]
for i,(name,role,task) in enumerate(roles):
 y=2.03+i*.9;txt(s,f'{i+1:02d}',.58,y,.65,.43,23,True,RED);txt(s,name,1.35,y,2.5,.42,17,True);txt(s,role,3.82,y,3.02,.42,17,True);txt(s,task,6.9,y,5.85,.61,15,False,GRAY);rect(s,.58,y+.68,12.15,.013,'C1C1B8')
note(s,'Speaker 4 | 6:40–7:25. Confirm actual contributions for each person. If inactive, disclose as required by the course.')
# 6
s,fg=base(6,'Pros & cons');heading(s,'What works. What does not.');txt(s,'STRENGTHS',.62,1.98,5.85,.45,21,True,RED);txt(s,'LIMITATIONS',7.0,1.98,5.7,.45,21,True,RED);rect(s,6.67,1.96,.014,4.7,'B7B8AF');pros=['Fast Greedy starting solution','Feasible whole-job genetic operators','Admissible shortest-time pathfinding','Online road-closure response','Independent benchmark verification'];cons=['No guarantee of global optimality','Fixed pickup/delivery pairings','Stochastic GA; parameter sensitivity','Repeated search and local replanning','Distance–time trade-off']
for i,(a,b) in enumerate(zip(pros,cons)):
 y=2.65+i*.73;txt(s,'+  '+a,.64,y,5.75,.65,19);txt(s,'−  '+b,7.02,y,5.65,.65,19)
note(s,'Speaker 5 | 7:25–8:15. Discuss distance versus time, stochastic search, fixed transfers, snapshot cost model and local rather than global reassignment.')
# 7
s,fg=base(7,'Future work');heading(s,'Where to take it next.','Extend the optimizer without breaking the benchmark contract.');future=[('01','Flexible transfer encoding','Change source/destination pairings, quantities and consolidate loads.'),('02','Global online reoptimization','Reassign unstarted jobs when roads disconnect or deadlines are threatened.'),('03','Incremental pathfinding','Reuse search state after road updates (D* Lite / LPA*).'),('04','Predictive demand','Forecast traffic and stock needs across a linked day; model special events.')]
for i,(n,title,desc) in enumerate(future):
 y=2.15+i*1.03;txt(s,n,.62,y,.8,.54,30,True,RED);txt(s,title,1.6,y,4.2,.5,20,True);txt(s,desc,6.0,y,6.55,.6,17,False,GRAY)
note(s,'Speaker 5 | 8:15–8:45. Explain these are future extensions, not implemented functionality.')
# 8
s,fg=base(8,'Extra functionality');heading(s,'Small features, real purpose.');img(s,R/'replanning.png',.6,2.0,7.35,4.6);txt(s,'User-injected incidents',8.26,2.08,4.55,.46,22,True);txt(s,'Block a road during execution. Successful reroute triggers a paper-cut lightbulb.',8.27,2.67,4.42,.97,17,False,GRAY);txt(s,'₽5.85 / km',8.25,3.78,4.57,.82,37,True,RED);txt(s,'Fuel estimate: 9 L/100 km × ₽65/L. Compare run costs, not unsupported daily revenue.',8.26,4.63,4.45,1.11,17,False,GRAY);txt(s,'Convergence plot + route JSON export',8.26,6.08,4.5,.6,17,True);note(s,'Speaker 5 | 8:45–9:15. Extra features: dynamic incident input, lightbulb, actual convergence history, fuel model. Holiday/event/road-surface inputs are outside the standard benchmark.')
# 9
s,fg=base(9,'Q&A & links',True);txt(s,'Questions?',.63,1.05,8.15,1.6,65,True,WHITE);txt(s,'1,000 complete scenarios.\n15.95% less total distance.',.68,3.0,7.7,1.3,31,True,OLIVE);txt(s,'GitLab: [insert actual public repository URL]',.72,5.18,7.8,.65,18,True,WHITE);txt(s,'Shared functionality: official benchmark v2 + evaluator\n[Insert benchmark team credit if known]',.72,6.03,7.9,.75,14,False,MUTED);img(s,A/'van.png',8.6,3.12,4.15,2.03);note(s,'Speaker 5 | 9:15–9:40. End by 10:00; 5-minute Q&A. Replace repository URL and benchmark credit before submission.')
P.save(OUT/'Krokant.pptx')
