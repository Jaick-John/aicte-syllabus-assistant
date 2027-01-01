"""Quick checks that need no model. Run: python test_assistant.py"""
import assistant as A

passages = [{"course": "PC208 Machine Learning", "text": "Course Title: Machine Learning Number of Credits: 3"},
            {"course": "", "text": "Physics-I carries 5.5 credits"}]
assert A.check_citations("Machine Learning has 3 credits [2].", passages) == ("Machine Learning has 3 credits [1].", {1})
assert A.check_citations("Machine Learning has 3 credits [9].", passages)[1] == {1}
assert A.check_citations("Bananas grow quickly [1].", passages) == ("Bananas grow quickly.", set())
assert A.check_citations("Physics-I carries 5.5 credits.", passages)[1] == {2}
assert A.check_citations("Physics-I carries 5.5 credits. This is stated in passage [2].", passages)[0] in (
    "Physics-I carries 5.5 credits.  [2]", "Physics-I carries 5.5 credits. [2]")
assert A.check_citations("Scott Murray wrote Interactive Data Visualization [2].", [
    {"course": "", "text": "Scott Murray, Interactive Data Visualization"},
    {"course": "", "text": "Interactive Data Visualization lab"}])[1] == {1}
for text in ("Not in the document.", "The document does not mention tuition fees.", "The passages do not state it.", "[2]",
             "The length is not explicitly stated in the provided documents.", "Stipends are not given. Not in the document."):
    assert A.is_refusal(text), text
for text in ("Audit courses carry no credits [1].", "Yes, 163 credits [2].",
             "Lab hours are not specified in the document, but lecture hours are 3 [1]."):
    assert not A.is_refusal(text), text
# A reply stopped by the length limit must say so.
bot = A.Assistant.__new__(A.Assistant)
bot.search = lambda question, mode: [{"page": 1, "pdf_page": 2, "course": "", "text": "Physics-I carries 5.5 credits"}]
for reason, expected in (("length", True), ("stop", False)):
    A.ollama = lambda *a, **k: {"message": {"content": "Physics-I carries 5.5 credits [1]."}, "done_reason": reason}
    assert bot.ask("Physics credits?")["answer"].endswith(A.CUT_SHORT) == expected, reason
print("All checks passed")
