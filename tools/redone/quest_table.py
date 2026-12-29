"""Who asks for what: the side quests of both parts. Everybody here is new; nobody the game already has says anything else."""

from dataclasses import dataclass

GROUP, KIND = 0, 1


@dataclass
class Quest:
    title: str
    who: str                        # "You see ..."
    part: int
    town: int                       # floor, row and column where the person stands
    row: int
    column: int
    person: str                     # picture
    ask: str
    wait: str                       # not done yet
    ready: str                      # done, the reward comes next
    after: str                      # from then on
    log: str                        # what the Quest Log says
    reward: str                     # "You receive ..."
    thing: str = ''                 # "You find ..."
    picture: object = 0             # of the thing: one of the game's icons or a new one
    floors: tuple = ()
    kills: int = 0
    prey: tuple = ()                # (GROUP or KIND, number)
    money: int = 0
    skill: int = 0
    attribute: int = 0
    item: tuple = ()                # category, type, 1 when enchanted
    heal: int = 0
    opens: int = 0                  # deepest floor the hero must have seen before this person is there


VERMIN = ((KIND, 51), (KIND, 54), (KIND, 62), (KIND, 20), (KIND, 21))
WOLVES = ((KIND, 52), (KIND, 56), (KIND, 57), (KIND, 58), (KIND, 59))
WOLVES_2 = ((KIND, 94), (KIND, 97), (KIND, 98), (KIND, 99), (KIND, 100), (KIND, 101))
UNDEAD, GIANTS = ((GROUP, 9),), ((GROUP, 2),)

QUESTS = (
    # ---- Part One: the hamlet
    Quest("The Widow's Ring", "Gudrun the widow", 1, 0, 10, 17, 'widow',
          "\"My Ulf dug for silver in the old mine, until the goblins came. They took his wedding ring from his hand. "
          "I do not ask for vengeance. But if you go down there, and you see a plain silver ring on the first level, "
          "bring it home to me.\"",
          "\"It is a plain ring, with a knot cut into it. It must be somewhere on the first level of the mine.\"",
          "Gudrun sees the ring in your hand and cannot speak.",
          "\"He is home now. The gods keep you on the road, as they did not keep my Ulf.\"",
          "Find the silver ring of Gudrun's husband on the first level of the mine, and bring it to her in the hamlet.",
          "300 copper pieces", "a plain silver ring", 0x58, (3,), money=300),
    Quest("The Miner's Lamp", "Ketil the old miner", 1, 0, 9, 8, 'miner',
          "\"Forty years I worked that mine, and one lamp lit every day of it. I dropped it on the second level when I ran, "
          "and my legs will not take me back. Fetch it, and I will teach you what the dark taught me. "
          "It is worth more than coin.\"",
          "\"Brass, with a dent in the side. Second level of the mine. You will know it when you see it.\"",
          "Ketil turns the lamp over and finds the dent with his thumb.",
          "\"Listen before you step. Wait before you strike. That is all forty years come to. Go well.\"",
          "Find Ketil's brass lamp on the second level of the mine, and bring it to him in the hamlet.",
          "one skill point", "an old brass lamp", 'lamp', (4,), skill=1, opens=3),
    Quest("Vermin in the Grain", "Leif the farmhand", 1, 0, 15, 16, 'boy',
          "\"The rats come out of the hills at night, and bats, and ants as long as my arm. They are in the grain, and "
          "winter is coming. Father says a hero has better things to do. But if you killed eight of them out there, "
          "rats or bats or ants or snakes, the rest might stay away.\"",
          "\"I still hear them at night. Rats, bats, ants and snakes, it does not matter which.\"",
          "Leif counts on his fingers while you tell him, and runs out of fingers.",
          "\"It was quiet last night! Father says he never doubted you. He did, though.\"",
          "Kill eight rats, bats, ants or snakes in the hills and the mine, then tell Leif in the hamlet.",
          "200 copper pieces and one attribute point", kills=8, prey=VERMIN, money=200, attribute=1),
    # ---- Part One: Bjarnarhaven
    Quest("The Peddler's Strongbox", "Hallbjorn the peddler", 1, 7, 12, 12, 'peddler',
          "\"I left the hamlet the morning before it burned. One morning! I bought bread there, and now there is nobody left "
          "to thank for it. The giant's men took my wagon on the road too. My strongbox went into the fortress, to the "
          "second level I would guess. Bring it, and a good part of it is yours.\"",
          "\"An iron box, no longer than your arm. The lock is good, so they will not have opened it. The second level of the fortress.\"",
          "Hallbjorn has the key ready before you put the box down.",
          "\"I am going south when the road is open. If we meet again, the bread is on me.\"",
          "Find the strongbox of Hallbjorn on the second level of the fortress, and bring it to him in Bjarnarhaven.",
          "1200 copper pieces", "an iron strongbox", 0x5C, (11,), money=1200),
    Quest("My Brother's Sword", "Sigrid the shieldwright", 1, 7, 8, 7, 'sigrid',
          "\"Eyvind went into that fortress in the spring, and he said he would be back for the hay. The man who fled told me "
          "he fell on the fourth level, with his sword in his hand. Find the sword. I want to know that somebody "
          "stood where he stood.\"",
          "\"The fourth level of the fortress. The hilt is wrapped in blue. I wrapped it myself.\"",
          "Sigrid holds the sword for a long time. Then she holds it out to you, hilt first.",
          "\"It was made to be carried in there, not to hang on my wall. Finish what he began.\"",
          "Find the sword of Eyvind on the fourth level of the fortress, and bring it to his sister Sigrid in Bjarnarhaven.",
          "Eyvind's enchanted sword", "Eyvind's sword", 0x4D, (13,), item=(6, 0x0C, 1), opens=10),
    Quest("Wolves at the Fold", "Torolf the huntsman", 1, 7, 14, 1, 'hunter',
          "\"The giant feeds them. Wolves, wild dogs, bears, they have all grown bold since he came. I am one bow, and they are many. "
          "Thin them out for me, six of them, wherever you meet them. I have a bow here that is too long for me now, "
          "and it should be in the hands of somebody who hunts.\"",
          "\"Wolves, dogs or bears, six of them. You will find them before they find you, if you are quiet.\"",
          "Torolf looks at the blood on your boots and nods.",
          "\"I lost no sheep this week. How does she shoot? Keep the string dry.\"",
          "Kill six wolves, wild dogs or bears, then tell Torolf in Bjarnarhaven.",
          "a long bow and 500 copper pieces", kills=6, prey=WOLVES, money=500, item=(3, 0x16, 0)),
    Quest("No Rest for the Dead", "Thora, novice of Odin", 1, 7, 17, 7, 'novice',
          "\"The dead of this valley were buried with the right words. Now they walk, because the one in the fortress calls "
          "them up. I am only a novice, and the priests will not let me go. Lay twelve of them to rest. Any that walk, "
          "bones or ghosts. I will say the words from here.\"",
          "\"I say the words every evening. Twelve, and I think the valley will sleep.\"",
          "Thora lays a hand on your brow, and the weight of the fortress falls off you.",
          "\"I hear them no longer. The priests ask me how. I tell them it was not I.\"",
          "Lay twelve of the undead to rest, then tell Thora in Bjarnarhaven.",
          "one skill point, and your wounds are healed", kills=12, prey=UNDEAD, skill=1, heal=1, opens=12),
    Quest("The Wooden Horse", "Inga, a little girl", 1, 7, 19, 19, 'girl',
          "\"My father cut me a horse, and it has a red saddle. The goblins took our cart and everything in it. Mother says it "
          "is only wood. They live in the big fortress. If you go in, can you look on the first floor? "
          "His name is Sleipnir, but he has only four legs.\"",
          "\"Did you see him? He has a red saddle. The first level.\"",
          "Inga does not say anything. She just holds the horse very tight.",
          "\"Sleipnir says thank you. He says you are very strong now. He can tell.\"",
          "Find Inga's wooden horse on the first level of the fortress, and bring it to her in Bjarnarhaven.",
          "two attribute points", "a small wooden horse with a red saddle", 'horse', (10,), attribute=2),
    Quest("The Lost Banner", "Brodd the old soldier", 1, 7, 12, 17, 'soldier',
          "\"Twenty of us went up against that fortress, thirty years ago, and I carried the banner. I came back and it did "
          "not. It will be with the giant's spoils, deep in, on the eighth level or near it. Bring it to me, and I "
          "will give you my shield and all I have put by. I have no use for either.\"",
          "\"Red, with a white bear. The eighth level of the fortress. If the giant has left anything of it.\"",
          "Brodd stands up straight. You had not noticed how tall the old soldier is.",
          "\"There were twenty of us. Now I can tell them where it hangs.\"",
          "Find the banner with the white bear on the eighth level of the fortress, and bring it to Brodd in Bjarnarhaven.",
          "4000 copper pieces and an enchanted shield", "a torn red banner with a white bear", 'banner', (17,),
          money=4000, item=(8, 8, 1), opens=14),
    # ---- Part Two
    Quest("The Weaver's Brooch", "Halla the weaver", 2, 0, 13, 23, 'weaver',
          "\"I wove for the king's hall, before. I still go to the gate sometimes, and look. The night they came I ran, and my "
          "mother's brooch caught on something and was gone. It was on the second level below the castle. "
          "It is a foolish thing to want back.\"",
          "\"Two gold wolves biting each other's tails. The second level under the castle.\"",
          "Halla laughs, for the first time in a long while by the sound of it.",
          "\"See? It still closes. They made things well in those days.\"",
          "Find the gold brooch of Halla on the second level below the castle, and bring it to her in the town.",
          "2500 copper pieces", "a gold brooch with two wolves", 0x4B, (4,), money=2500),
    Quest("The Gravedigger's Count", "Orm the gravedigger", 2, 0, 28, 3, 'digger',
          "\"I put them down, and they get up again. It is hard on a man who takes pride in his work. Somebody below that castle is "
          "calling them. Put twenty of them back for me, and make it last. I learned a thing or two about the dead "
          "that I can teach you.\"",
          "\"Twenty, I said. I keep a tally. It is the only way in my trade.\"",
          "Orm cuts one last notch into the handle of his spade.",
          "\"Quiet as a grave, as they say. I say it more than most.\"",
          "Lay twenty of the undead to rest, then tell Orm the gravedigger in the town.",
          "one skill point and 2000 copper pieces", kills=20, prey=UNDEAD, skill=1, money=2000),
    Quest("The Lay of the King", "Vigdis the skald", 2, 0, 12, 30, 'skald',
          "\"There is a lay about King Lifthransir, and nobody living knows the end of it. His own skald wrote it down. When the "
          "castle fell the pages were scattered. I have asked everybody who came back. One lies on the fourth level, "
          "they say, one on the seventh and one on the tenth. Bring them, and the king will be remembered.\"",
          "\"Three pages. The fourth level, the seventh and the tenth. I cannot sing half a king.\"",
          "Vigdis reads all three pages standing in the street, and people walk around her.",
          "\"I sang it last night. The hall was silent after. Your name is in it now. Near the end.\"",
          "Find the three pages of the king's lay on the fourth, seventh and tenth level below the castle, and bring them to Vigdis in the town.",
          "two skill points", "a page of the king's lay", 0x47, (6, 9, 12), skill=2, opens=4),
    Quest("Iron from the Sky", "Steinar the smith's apprentice", 2, 0, 17, 31, 'smith',
          "\"The dwarves worked under that castle once. My master says they had a lump of iron that fell from the sky, and left it when "
          "they went. He says it is a tale. I say it is on the eighth level. Bring it to me and I will show him what an "
          "apprentice can do. You will wear what I make of it.\"",
          "\"It will be black, and heavier than it looks. The eighth level.\"",
          "Steinar has the fire hot already. You wait, and the hammer does not stop until dark.",
          "\"My master has not said a word about it. He just keeps looking at your head.\"",
          "Find the iron that fell from the sky on the eighth level below the castle, and bring it to Steinar in the town.",
          "an enchanted helmet of meteoric steel", "a lump of iron from the sky", 'iron', (10,), item=(9, 4, 1), opens=7),
    Quest("The Empty Hook", "Ragna the shieldmaiden", 2, 0, 13, 12, 'maiden',
          "\"That hook on the wall is for my husband's shield. He held the stair on the twelfth level so that others could "
          "get out. I met three of them. They have children now. I would go myself, but I promised him I would not. "
          "Find it for me.\"",
          "\"A great steel shield, and a long way down. The twelfth level.\"",
          "Ragna hangs the shield on its hook, looks at it, and takes it down again.",
          "\"It looked wrong there. He never could stand to be idle. Hold a stair with it, if you must.\"",
          "Find the shield of Ragna's husband on the twelfth level below the castle, and bring it to her in the town.",
          "a great enchanted shield of meteoric steel", "a great steel shield", 0x51, (14,), item=(8, 12, 1), opens=11),
    Quest("The Hunter's Share", "Bui the hunter", 2, 0, 3, 24, 'bui',
          "\"I have hunted these hills since I could walk. Now the hills hunt me. Wolves, bears, and worse, things with a lion's body "
          "and a tail like a flail. Take eight of them, and I can feed my family again. My grandfather had a bow from "
          "the elves. He would have liked you to have it.\"",
          "\"Wolves, dogs, bears or manticores. Eight. Watch the tails.\"",
          "Bui unwraps a long bundle of oiled cloth.",
          "\"We had venison last night. The children asked who you were. I said a friend.\"",
          "Kill eight wolves, wild dogs, bears or manticores, then tell Bui in the town.",
          "an elven bow", kills=8, prey=WOLVES_2, item=(3, 0x17, 0)),
    Quest("The Wall of the Town", "Kolbein of the watch", 2, 0, 33, 23, 'guard',
          "\"I count the men on the wall every night. Then I count the giants that could come up out of that castle. I do "
          "not like the sums. Ogres, trolls, giants, it is all the same to a wall. Kill eight of them down there, and I "
          "will see that the town pays you what it would have paid for stone.\"",
          "\"Eight of the big ones. Ogres and trolls count.\"",
          "Kolbein does his sums again, and this time they come out.",
          "\"I slept last night. My wife woke me to ask what was wrong.\"",
          "Kill eight ogres, trolls or giants, then tell Kolbein in the town.",
          "15000 copper pieces and two attribute points", kills=8, prey=GIANTS, money=15000, attribute=2, opens=9),
    Quest("The Frost Flower", "Eir the healer", 2, 0, 33, 27, 'healer',
          "\"There is a fever in the houses by the south wall. I know one cure. It is a white flower that grows where no sun "
          "comes, on the cold stone of the fifteenth level. I would not ask if there were another. There are nine sick, "
          "and four of them are small.\"",
          "\"It is white, and cold to touch. The fifteenth level. Please hurry.\"",
          "Eir is already grinding the petals before you have finished speaking.",
          "\"All nine are on their feet. I kept a little of the draught for you. You look as if it did you good.\"",
          "Find the frost flower on the fifteenth level below the castle, and bring it to Eir in the town.",
          "three attribute points, and your wounds are healed", "a white flower, cold as ice", 'flower', (17,), attribute=3, heal=1, opens=14),
    Quest("The Peddler's Last Bargain", "Hallbjorn the peddler", 2, 0, 29, 33, 'peddler',
          "\"I have walked every road in the north, and I end up here, at the worst castle of them all. There was a lord here once "
          "who owed me money, and his seal is as good as his word. It will be on the eighteenth level with the rest of his "
          "luck. Bring it, and I will give you the best thing on my cart.\"",
          "\"A gold seal with a ship on it. The eighteenth level. Do not let anybody stamp anything with it.\"",
          "Hallbjorn weighs the seal in his hand and digs at the very bottom of his cart.",
          "\"A good bargain leaves both sides thinking they cheated. Do you? I do.\"",
          "Find the gold seal with the ship on the eighteenth level below the castle, and bring it to Hallbjorn in the town.",
          "an enchanted ring of protection and 5000 copper pieces", "a gold seal with a ship", 'seal', (20,), money=5000, item=(13, 1, 1), opens=17),
    Quest("The Raven's Feather", "A one-eyed wanderer", 2, 0, 45, 30, 'wanderer',
          "\"You have come a long way from a burned farm. Do not ask how I know it. I keep two ravens, and one of them flew down "
          "there to see what Surtur is about. It came back a feather short. The twenty-second level. Bring me the feather. "
          "I do not like to leave anything of mine in his house.\"",
          "\"Black, and longer than your hand. You will find that it does not burn.\"",
          "The wanderer puts the feather in his hat. Somewhere above you a raven laughs.",
          "\"I gave an eye for what I know. You got yours cheaper. Use it well, down there.\"",
          "Find the raven's feather on the twenty-second level below the castle, and bring it to the wanderer in the town.",
          "two skill points and two attribute points", "a long black feather", 'feather', (24,), skill=2, attribute=2, opens=21),
)

# Hallbjorn knows you when you brought him his strongbox in Part One
REMEMBERED = (3, 17,
              "\"You! The one who brought my strongbox out of that fortress. I owe you bread, and I pay my debts. Eat. There was a lord "
              "in this castle once who did not pay his, and his seal is as good as his word. It will be on the eighteenth level "
              "with the rest of his luck. Bring it, and I will give you the best thing on my cart.\"")
HAMLET = 3                          # the first quests end when the hamlet burns

PEOPLE = ('widow', 'miner', 'boy', 'peddler', 'sigrid', 'hunter', 'novice', 'girl', 'soldier', 'weaver', 'digger', 'skald',
          'smith', 'maiden', 'bui', 'guard', 'healer', 'wanderer')
THINGS = ('lamp', 'horse', 'banner', 'iron', 'flower', 'seal', 'feather')
ICONS = 0x0A60


def icon(name):
    return name if isinstance(name, int) else ICONS + (PEOPLE + THINGS).index(name)


def data():
    """The table and its texts as NASM source."""
    lines, texts = ['quests:'], []

    def text(value):
        if not value:
            return '0'
        name = f't{len(texts)}'
        texts.append(f"{name}: db {','.join(str(b) for b in value.encode('ascii'))},0")
        return name

    preys = {}
    for number, q in enumerate(QUESTS):
        assert len(q.floors) <= 3 and (len(q.floors) > 0) != (q.kills > 0) and q.kills < 60 and q.money < 0x8000
        assert max(len(t) for t in (q.ask, q.wait, q.ready, q.after, q.log)) < 480
        prey = preys.setdefault(q.prey, f'prey{len(preys)}') if q.prey else '0'
        floors = tuple(q.floors) + (0,) * (3 - len(q.floors))
        item = q.item or (0, 0, 0)
        lines.append(f'dw {text(q.title)},{text(q.who)},{text(q.ask)},{text(q.wait)},{text(q.ready)},{text(q.after)},{text(q.log)},'
                     f'{text(q.reward)},{text(q.thing)},{icon(q.person)},{icon(q.picture)},{prey},{q.money}')
        lines.append(f'db {q.part},{q.town},{q.row},{q.column},{floors[0]},{floors[1]},{floors[2]},{q.kills or len(q.floors)},'
                     f'{q.skill},{q.attribute},{item[0]},{item[1]},{item[2]},{q.heal},{q.opens}')
    for prey, name in preys.items():
        lines.append(f"{name}: db {','.join(f'{a},{b}' for a, b in prey)},255")
    lines += [f'remembered: db {REMEMBERED[0]},{REMEMBERED[1]}', f'dw {text(REMEMBERED[2])}']
    return '\n'.join(lines + texts) + f'\nQUESTS equ {len(QUESTS)}\nHAMLET equ {HAMLET}\n'
