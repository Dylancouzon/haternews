import re

snark = re.compile(
    r"why (would|on|not just)|extra steps|who (asked|wants|needs|would)|nobody|no one|i hate|just use|what.s wrong with|isn.t this just|waste of|terrible|useless|reinvent|solution (looking|in search)|will never|fancy|dumbest|never (going to |gonna )?(use|buy|work|pay|trust)|absurd|glorified|what.s the point|yet another|ridiculous|snake oil|pointless|hard pass|could possibly|can.t wait|sounds like a|don.t (need|want)|don.t see (why|the point)|why do we need",
    re.I,
)
weak = re.compile(
    r"\b(i agree|thanks|thank you|love this|congrats|cool|great job|good luck|awesome|actually like|you.re right|not sure|curious|op|tfa|article|author|submission|link|email me|please|edit:|how do i)\b",
    re.I,
)
acid = re.compile(
    r"hate |absurd|i (really |absolutely )?(do not|don.t|wouldn.t|never) (need|want|use|trust|buy|pay)|insane|why (on earth|would anyone|would i |would anybody|in the world)|who (would|needs|asked|wants)|don.t get (it|the)|disaster|buzzword|terrible|extra steps|will never (work|take|replace|catch)|nobody (wants|needs|asked|will)|nonsense|snake oil|over.engineer|a solution (in|for|looking)|ridiculous|no one (wants|needs|asked|will)|useless|pointless|why (not|don.t you) just (write|use)|i can.t wait|problem (that |which )?doesn.t|yet another|hard pass|just what we need|reinvent|i fail to see|glorified|do we (really )?need|waste of|what could (possibly )?go wrong|dumbest|stupid|annoy|overhyped|joke|wrong with just|worst|what.s the point|bad idea|really necessary",
    re.I,
)


def spice(l, keys):
    l = l.lower().replace("’", "'")
    if (
        re.match(r"(why not |you can |could you |i |please )?(just )?use ", l)
        and len(l.split()) < 10
    ):
        return -0.35
    if re.search(
        "why would (that|they|it)|who would have|who would.ve|i don't (think|know)|what.s wrong with (the |a |an )?",
        l,
    ):
        return -0.13
    score = 0.16 * bool(snark.search(l)) + 0.26 * bool(acid.search(l))
    if re.search(
        "extra steps|on earth|solution (in|looking)|who asked|what could|glorified|hard pass|waste of|snake oil|i hate|why would anyone|just what we need|insane|dumbest|buzzword",
        l,
    ):
        score += 0.09
    if len(l) < 39:
        score -= 0.08
    if 45 <= len(l) <= 120:
        score += 0.06
    if len(l) > 145:
        score -= 0.09
    if l.count("?") + l.count("!") + l.count(".") >= 2 and len(l) < 136:
        score += 0.05
    if weak.search(l) or l.startswith(
        ("yes", "no,", "agreed", "exactly", "yeah,", "as a ")
    ):
        score -= 0.22
    return score
