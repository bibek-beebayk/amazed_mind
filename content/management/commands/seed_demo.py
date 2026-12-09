from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from content.models import Article, Fact, Topic, Video

TOPICS = [
    ("Space and scale", "#FFC93C", "Stories about things far too big, far too small or far too far away to picture. We try anyway."),
    ("Paradoxes", "#FF8C7F", "Puzzles where the obvious answer is wrong, and why."),
    ("The mind", "#C2A8FF", "How your brain surprises, tricks and amazes you."),
    ("History", "#58D8C4", "Real events that sound made up."),
    ("Nature", "#9BE27C", "Living things doing astonishing things."),
    ("Science", "#8FBBFF", "How the world works, explained simply."),
]

BIRTHDAY = """Walk into a room of 23 strangers and ask for their birthdays. Most people guess you would need far more people before two of them match. In fact the chance is already better than 50 percent. That surprise is why it is called a paradox, even though the math is sound.

## Why it feels wrong

There are 365 days in a year, so 23 people sounds like a tiny sample. Our intuition asks, "what are the chances someone shares *my* birthday?" That answer really is small. The paradox asks something bigger: the chance that *any two* people in the room match.

## Count the pairs, not the people

With 23 people there are 253 different pairs, and every pair is a fresh chance for a match. Pairs grow much faster than people do, so the chances add up quickly.

!!! tip "Did you know?"
    With 70 people in the room, the chance of a shared birthday is above 99.9 percent.

## The math, step by step

It is easier to find the chance that nobody matches, then flip it. The second person must avoid the first person's birthday, a 364 in 365 chance. The third must avoid two birthdays, and so on.

`364/365 × 363/365 × 362/365 × … × 343/365 ≈ 0.493`

So the chance that nobody matches is about 49.3 percent, which leaves about 50.7 percent for at least one match.
"""

VENUS = """Venus turns on its axis so slowly that one full rotation takes about 243 Earth days. One trip around the Sun takes only about 225 Earth days. So on Venus, a day lasts longer than a year.

## A planet that spins backwards

Venus also rotates in the opposite direction to most planets, which means that if you could stand on its surface, the Sun would rise in the west.

!!! tip "Did you know?"
    A single sunrise-to-sunrise day on Venus is shorter than its rotation period because the planet's orbit and backwards spin combine, so the Sun-based day is about 117 Earth days.
"""

NIGHT = """If the universe were infinite and full of stars everywhere, every line of sight would end on a star, and the night sky would blaze as bright as the surface of a star. It does not. This puzzle is known as Olbers' paradox.

## The answer is time

The universe has a finite age, about 13.8 billion years. Light from very distant stars has not had time to reach us yet, so we only see a limited bubble of the universe.

## Expansion helps too

The universe is also expanding, which stretches light to longer, dimmer wavelengths. Together, a finite age and an expanding universe keep the night sky dark.
"""

MONTY = """You are on a game show with three doors. One hides a car, the other two hide goats. You pick a door. The host, who knows where the car is, opens another door to reveal a goat and offers you a swap. Should you switch?

## Yes, you should

Your first pick has a 1 in 3 chance of being right, and that does not change when the host opens a door. The other 2 in 3 chance now sits entirely on the one remaining door. Switching wins two times out of three.

!!! tip "Did you know?"
    The puzzle became famous in 1990 when a reader's letter in a magazine column sparked thousands of angry replies, including some from mathematicians.
"""

LIGHT = """A light-year is a measure of distance, not time. It is how far light travels in one year, which is about 9.46 trillion kilometres.

## A scale to feel it

Light takes about 8 minutes to reach us from the Sun, and the nearest star beyond the Sun, Proxima Centauri, is about 4.2 light-years away.

## Looking back in time

Because light takes time to travel, looking at distant objects means seeing them as they were in the past. The farther away, the older the light.
"""

MIND = """Coincidences feel rare, but the birthday paradox shows why they are not. With many people, many days and many events, some surprising match is almost guaranteed to turn up somewhere.

## We notice hits and forget misses

You remember the time you thought of a friend and they called. You forget the hundreds of times you thought of them and nothing happened.

## Pairs again

Just like in a room of people, the number of possible pairs of events in your life is enormous, so some of them will line up by chance.
"""

ARTICLES = [
    ("The Birthday Paradox, Explained Simply", "Paradoxes", "Put 23 people in a room and the odds that two share a birthday are better than a coin flip. It sounds impossible. Here is why it is not.", BIRTHDAY, "birthday",
     "Matches depend on pairs, and pairs grow much faster than people.\nThe same idea explains why coincidences feel rarer than they are.\nReal birthdays are slightly uneven, which makes matches a little more likely.", True),
    ("A Day on Venus Is Longer Than Its Year", "Space and scale", "Venus spins so slowly that one rotation takes about 243 Earth days, while one trip around the Sun takes about 225.", VENUS, "", "A rotation on Venus takes about 243 Earth days.\nIts orbit around the Sun takes about 225 Earth days.", False),
    ("Why Is the Night Sky Dark?", "Space and scale", "If the universe is full of stars, why is the sky not blazing white? The answer says something deep about time.", NIGHT, "", "The universe has a finite age.\nExpansion dims and stretches distant light.", False),
    ("The Monty Hall Problem, Without the Headache", "Paradoxes", "Switch doors or stay? The answer is clear once you see where the probability goes.", MONTY, "", "Switching wins two times out of three.", False),
    ("How Big Is a Light-Year, Really?", "Space and scale", "A light-year measures distance, not time. Here is a way to feel how far it is.", LIGHT, "", "One light-year is about 9.46 trillion kilometres.", False),
    ("Why Coincidences Feel Rarer Than They Are", "The mind", "Your brain remembers the hits and forgets the misses. The math backs it up.", MIND, "", "We remember hits and forget misses.\nThe number of possible pairs of events is huge.", False),
]

FACTS = [
    "A day on Venus (one rotation) is longer than a year on Venus.",
    "A light-year is about 9.46 trillion kilometres.",
    "Light from the Sun takes about 8 minutes to reach Earth.",
]


class Command(BaseCommand):
    help = "Create demo topics, articles, videos and facts."

    def handle(self, *args, **opts):
        topics = {}
        for i, (name, color, desc) in enumerate(TOPICS):
            topics[name], _ = Topic.objects.get_or_create(name=name, defaults={"color": color, "description": desc, "order": i})

        videos = []
        for i in range(6):
            v, _ = Video.objects.get_or_create(
                youtube_id=f"DEMOVIDEO{i:02d}",
                defaults={"title": f"Sample video {i + 1} (replace with sync_youtube)",
                          "published_at": timezone.now() - timedelta(days=i * 3)})
            videos.append(v)

        now = timezone.now()
        for i, (title, topic, excerpt, body, widget, takeaways, featured) in enumerate(ARTICLES):
            Article.objects.get_or_create(title=title, defaults={
                "topic": topics[topic], "excerpt": excerpt, "body": body, "widget": widget,
                "takeaways": takeaways, "sources": "[Add your sources here]",
                "is_featured": featured, "is_published": True,
                "published_at": now - timedelta(days=i * 2),
                "related_video": videos[0] if i == 0 else None,
            })

        for text in FACTS:
            Fact.objects.get_or_create(text=text, defaults={"show_on": None} if text == FACTS[0] else {})
        self.stdout.write(self.style.SUCCESS("Demo content created."))
