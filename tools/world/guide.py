"""Shared interface vocabulary and sources for the guided test."""
from __future__ import annotations

from base64 import b64encode
from hashlib import sha256

from veritas.data import parse_jsonl
from veritas.protocol import read_file
from veritas.world import LANGUAGES
from .portable import HERE, label_script, script_data
from . import anchor, relay

FIELDS = frozenset("""
    guide testTitle testLead oneAI twoAI shortSet mediumSet allSet readerName beginTest newTest
    openTest saveTest fileNote copyNote fresh samePrompt output pasteWarning nameError testDamaged
    testMismatch compareFile addAI reviewResults showDifferences openPair archiveTitle archiveNote
    evidence userTable mapOpen mapLead mapError mapSelect mapPreview mapApply chooseOne constantUnit
    separator autoSeparator tabSeparator report printReport privateReport shareSafe shareWarning
    privateOnly draftNote sourceChoice modeChoice readerChoice questionLocale reportNote ready
    seeAnswers
""".split())
ANALYSIS = frozenset("""
    readerCount multiPrompt stress stressNote stability originalView rowOrder
    wording bothChanges allFour mixedPass allFail allPass passFlips
    flipsNote losses gains answerChanges fourViews explore chartHint
    citationsOff rightNumber formatErrors lowBetter highBetter summaryTable focusModel
    everyModel correctA correctB why requiredRows reportedRows rowAbsent
    noSupport expectOne echoError formatHelp unavailable nextSteps adviseRisk
    adviseRows adviseValues adviseOther adviseSuccess adviseFlips method methodText
    denomText historyTitle historyNote historyEmpty historyLabel historySave historyOK
    historyGrouping historyDelete historyClear historyConfirm historyError historyBackup historyImport
    historyInvalid historyDate historyChange historySession joinHint relayOpen relayNote
    relaySwitch privateNote summaryOnly
""".split())
TRIAL = frozenset("""
    trialTitle trialIntro extraInstruction trialHint useExample trialInvalid newUnsafe resolvedUnsafe
    saveFailures retestTitle retestNote targetCases controlCases rowInId questionInCitations sameAmount
    halfConflict localGuide localHelp newTrial trialChoice modelsChoice anchorOpen anchorNote originalOnly
    filterIDs fromSet
    anchorAll anchorDesign anchorSlice anchorTry anchorSave ferryRoutes siloStock temperatureProbes unsupportedNote markdownFence lineBreaks
    schemaHint localCheck localVerify invalidBefore invalidAfter commandCopy
""".split())
DECISION = frozenset("""
    qualifier noQualifier qualifierNote repeatedLabel packetHelp findRows evidenceOnly fullTable
    byTask lookupTask attemptCheck hiddenRisk hiddenNote allViews wilsonNote smallWarning
    reviewInspect reviewTie reviewRepeat reviewCandidate ppDelta leaveBlocks leaveTables decisionNote
    mixedWarning onlyValid residualWarning unstableWarning targetedWarning validityWarning riskWarning evidenceWarning
    newVisible wasHidden gainedInvalid gridTitle gridHelp gridMismatch gridOrder gridFile gridDetail gridClear
""".split())
SOURCES = ("map_ui.js", "archive_pair.js", "insights.js", "history_store.js", "history.js", "trial_ui.js",
           "decision_ui.js", "relay_ui.js", "anchor_ui.js", "report_ui.js",
           "guide_review.js", "guide_ui.js")


def labels() -> dict:
    entries, = parse_jsonl([read_file(HERE / "guide.json").decode()], "guide.json")
    analysis, = parse_jsonl([read_file(HERE / "analysis.json").decode()], "analysis.json")
    trial, = parse_jsonl([read_file(HERE / "trial.json").decode()], "trial.json")
    decision, = parse_jsonl([read_file(HERE / "decision.json").decode()], "decision.json")
    if (any(set(x) != set(LANGUAGES) for x in (entries, analysis, trial, decision))
            or FIELDS & ANALYSIS or TRIAL & (FIELDS | ANALYSIS) or DECISION & (FIELDS | ANALYSIS | TRIAL)):
        raise ValueError("incomplete guide language list")
    for code, row in entries.items():
        if (type(row) is not dict or set(row) != FIELDS or set(analysis[code]) != ANALYSIS
                or set(trial[code]) != TRIAL or set(decision[code]) != DECISION):
            raise ValueError(f"{code}: unknown or missing guide labels")
        row.update(analysis[code])
        row.update(trial[code])
        row.update(decision[code])
        if any(
            type(s) is not str or not s or s.strip() != s or not s.isprintable() or "\ufffd" in s
            for s in row.values()
        ):
            raise ValueError(f"{code}: incomplete guide labels")
    return entries


def replay_script(relay_data: dict, anchor_data: dict) -> str:
    """Share repeated text across 1,200 recordings without parsing or repairing a reply."""
    strings = {}

    def compact(block):
        # A literal split / join also preserves escapes, spacing, empty strings
        # and unfinished answers. The browser checks the full test digest next.
        outputs = [[[strings.setdefault(part, len(strings)) for part in raw.split('"')]
                    for raw in run] for run in block["outputs"]]
        return dict(block, outputs=outputs)

    first = dict(relay_data, languages={key: compact(v) for key, v in relay_data["languages"].items()})
    second = dict(anchor_data, sessions={key: compact(v) for key, v in anchor_data["sessions"].items()})
    return """const [RelayData,AnchorData]=(()=>{
  const [words,relay,anchor]=""" + script_data([list(strings), first, second]) + """;
  for(const block of [...Object.values(relay.languages),...Object.values(anchor.sessions)]) {
    block.outputs=block.outputs.map(run=>run.map(parts=>parts.map(i=>words[i]).join('"')));
  }
  return [relay,anchor];
})();"""


def script(ui: dict) -> str:
    words = labels()
    if any(set(words[code]) & set(ui[code]) for code in LANGUAGES):
        raise ValueError("guide labels shadow interface labels")
    style = read_file(HERE / "report.css").decode()
    if "</style" in style.lower() or "\r" in style:
        raise ValueError("unexpected report stylesheet")
    fingerprint = b64encode(sha256(style.encode()).digest()).decode("ascii")
    return "\n".join(("const GuideWords=" + label_script(words) + ";",
                      replay_script(relay.build(), anchor.build()),
                      "const GuideReportStyle=" + script_data("<style>" + style + "</style>") + ";",
                      "const GuideReportHash=" + script_data(fingerprint) + ";",
                      *(read_file(HERE / name).decode() for name in SOURCES)))
