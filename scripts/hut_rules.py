# Seven people in a hut on Mars. Every morning the dice fall; every evening the members choose. Nobody can throw again.
# DICE are public random numbers from drand.sh, one for each morning at 10:45 UTC. CHOICES were made the evening before.
import hashlib
DICE = []
CHOICES = []

JOB = {"Ines": "mends things", "Ruth": "is the doctor", "Cal": "is Ruth's grown son, and good for nothing yet", "Tom": "cooks",
       "Vera": "grows the food", "Sam": "drives", "Lil": "is Sam's sister, and sings"}
LOVES = {"Ines": ["Tom"], "Ruth": ["Cal"], "Cal": ["Ruth", "Lil"], "Tom": ["Vera", "Ines"], "Vera": ["Tom"], "Sam": ["Lil"], "Lil": ["Sam", "Cal"]}
body = {n: 3 for n in JOB}          # 3 is well, 0 is dead
heart = {n: 3 for n in JOB}         # 3 is cheerful, at 0 something gives
ill, broken, buried, food, hungry = set(), set(), [], 24, 0


def day(number, seed, choice):
    global food, hungry
    count = 0

    def die(sides):
        nonlocal count
        count += 1
        return int(hashlib.sha256(f"{seed}/{count}".encode()).hexdigest(), 16) % sides + 1

    alive = lambda: [n for n in JOB if body[n] > 0]
    fit = lambda n: body[n] > 1 and n not in ill
    today = number == len(DICE)     # the days before are played again, and only today is printed
    show = lambda text: print(text) if today else None
    say = lambda text: show("  " + text)
    show(f"DAY {number}")
    weather = ["a dust storm", "bitter cold", "bitter cold", "clear", "clear", "clear"][die(6) - 1]
    say(f"Weather: {weather}.")

    # What was chosen last night is done first.
    thing = choice.get("mend")
    if thing in broken:
        if die(6) >= (2 if fit("Ines") else 5):
            broken.discard(thing)
            say(f"The {thing} is mended.")
        else:
            say(f"The {thing} can't be mended today." if fit("Ines") else f"The {thing} stays broken. Without Ines nobody knows how.")
    who = choice.get("nurse")
    if who in alive() and (who in ill or body[who] < 3):
        if die(6) >= (3 if fit("Ruth") and who != "Ruth" else 5):
            ill.discard(who)
            body[who] = min(3, body[who] + 1)
            say(f"{who} is nursed, and is better for it.")
        else:
            say(f"{who} is nursed, and it doesn't help.")
    who = choice.get("trip")
    if who in alive() and "rover" not in broken:
        luck = die(6)
        if weather == "a dust storm" and luck <= 4:
            body[who] = max(0, body[who] - 2)
            say(f"{who} drives out for food and the storm catches the rover. {who} crawls back empty-handed, badly hurt." if body[who] else f"{who} drives out for food into the storm, and doesn't come back.")
        elif luck == 1:
            broken.add("rover")
            say(f"{who} drives out for food. The rover dies halfway, and {who} walks home with nothing.")
        else:
            food += 14
            say(f"{who} drives out and brings back 14 meals.")
    who = choice.get("kind")
    if who in alive():
        heart[who] = min(3, heart[who] + 2)
        say(f"Everybody has been good to {who}.")

    # Then what nobody chose.
    for thing in ["heater", "pump", "lamp", "radio", "rover"]:
        if thing not in broken and die(8) == 1:
            broken.add(thing)
            say(f"The {thing} breaks.")
    for n in alive():
        if n not in ill and die(14) == 1:
            ill.add(n)
            say(f"{n} wakes up ill.")
    if not {"lamp", "pump"} & broken and "Vera" in alive() and fit("Vera"):
        food += 4
    half = choice.get("share") == "half"
    need = (len(alive()) + 1) // 2 if half else len(alive())
    hungry = 0 if food >= need and not half else hungry + 1
    if food < need:
        say(f"There are {food} meals left for {len(alive())} people. Everybody is weaker.")
    food = max(0, food - need)
    freezing = "heater" in broken and weather != "clear"
    if freezing:
        say("The heater is off and the night is freezing.")
    before = dict(body)
    for n in alive():
        worse = (n in ill) + (freezing and n in ill) + (hungry >= 2 or need > food + need)
        body[n] = max(0, body[n] - worse)
        heart[n] = max(0, heart[n] - (freezing or hungry > 0) - ("radio" in broken and n == "Lil"))
    for n in [n for n in JOB if body[n] == 0 and n not in buried]:
        buried.append(n)
        ill.discard(n)
        say(f"{n.upper()} DIES.")
        for other in alive():
            heart[other] = max(0, heart[other] - (3 if n in LOVES[other] else 1))
    for n in alive():
        if heart[n] == 0:
            heart[n] = 1
            what = die(4)
            whole = [t for t in ["heater", "pump", "lamp", "radio", "rover"] if t not in broken]
            others = [m for m in alive() if m != n]
            if what == 1 and whole:
                thing = whole[die(len(whole)) - 1]
                broken.add(thing)
                say(f"{n} can't bear any more and smashes the {thing}.")
            elif what == 2 and food:
                lost = min(food, 5)
                food -= lost
                say(f"{n} can't bear any more and throws {lost} meals out of the airlock.")
            elif others:
                m = others[die(len(others)) - 1]
                heart[m] = max(1, heart[m] - 1)
                say(f"{n} can't bear any more and says something to {m} that can't be taken back.")
    word = {3: "well", 2: "weak", 1: "very weak"}
    mood = {3: "cheerful", 2: "quiet", 1: "close to breaking"}
    show(f"  Tonight: {food} meals. Broken: {', '.join(sorted(broken)) or 'nothing'}.")
    for n in alive():
        show(f"  {n:<5}{word[body[n]] + (', ill' if n in ill else ''):<16}{mood[heart[n]]}")
    if buried:
        show("  Buried: " + ", ".join(buried))


for number, (seed, choice) in enumerate(zip(DICE, CHOICES), 1):
    day(number, seed, choice)
