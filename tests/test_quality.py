from app.evaluation.quality import evaluate
def test_flags_short_script_and_missing_evidence():
 report=evaluate("سلام. متن کوتاه آزمایشی.",20,0); assert report.word_count>0; assert {f.criterion for f in report.findings}>={"duration","evidence"}
def test_detects_repeated_paragraph():
 p="این پاراگراف بلند برای آزمایش تشخیص تکرار متن در سیستم ارزیابی است و اطلاعات کافی دارد."
 assert any(f.criterion=="repetition" for f in evaluate(p+"\n"+p,3,1).findings)
