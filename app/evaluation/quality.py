import re
from app.schemas import Finding,QualityReport
def evaluate(script:str,target_minutes:int,evidence_count:int)->QualityReport:
 words=re.findall(r"\\S+",script); findings=[]; minutes=len(words)/130
 if len(words)<target_minutes*90: findings.append(Finding(criterion="duration",severity="warning",message="Script appears shorter than requested duration.",instruction=f"Expand useful explanations toward {target_minutes*120} words without filler."))
 if not re.search(r"(?m)^(میزبان|راوی|گوینده|مجری)",script): findings.append(Finding(criterion="audio_format",severity="warning",message="Speaker/narration structure is not explicit.",instruction="Add clear speaker labels and audio-friendly delivery."))
 paragraphs=[re.sub(r"\\W+","",p.lower()) for p in script.splitlines() if len(p.strip())>60]
 if len(paragraphs)!=len(set(paragraphs)): findings.append(Finding(criterion="repetition",severity="error",message="Repeated long paragraph detected.",instruction="Remove duplicate paragraphs."))
 if not evidence_count: findings.append(Finding(criterion="evidence",severity="warning",message="No source evidence attached; claims are not independently grounded.",instruction="Qualify uncertain claims or add source-supported evidence."))
 score=max(40,100-sum(20 if f.severity=="error" else 8 for f in findings))
 return QualityReport(score=score,passed=not any(f.severity=="error" for f in findings),findings=findings,word_count=len(words),estimated_minutes=round(minutes,1))
