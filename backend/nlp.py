import random
import re

from backend.config import settings
from backend.object_catalog import HuntObject


POETIC_RIDDLES: dict[str, tuple[str, ...]] = {
    "bottle": (
        "I carry clear rivers though I never run, sealed at the top till thirst has begun.",
        "I stand like a tower with treasure inside, twist off my crown and refreshment will glide.",
        "I hold little oceans in plastic or glass; find me before thirty seconds pass.",
    ),
    "cup": (
        "I have a wide mouth but I never speak, I hold your drinks when you are thirsty or weak.",
        "Empty, I wait with a hollow heart; filled, I become the refreshment cart.",
        "I cradle warm comfort or water so cool; lift me with care, that is the rule.",
    ),
    "bowl": (
        "I am a small moon with a valley inside, where cereal, soup, or snacks may hide.",
        "Round as a nest and open to all, I catch tasty treasures before they fall.",
        "I hold what is served but never take a bite; find my curved shape in the kitchen light.",
    ),
    "spoon": (
        "I have a tiny silver lake at my end, carrying soup like a helpful friend.",
        "I dive into bowls but never can swim, lifting small oceans up to the rim.",
        "My handle is long, my little scoop gleams; I rescue cereal from milky streams.",
    ),
    "fork": (
        "I wear little teeth but never bite alone, lifting food from plate to throne.",
        "With pointed fingers standing in a row, I catch small bites and help them go.",
        "I am not a comb though teeth I keep; find me where plates and napkins sleep.",
    ),
    "banana": (
        "I curve like a smile in a jacket of gold, peel back my coat and sweetness unfolds.",
        "Yellow outside and soft within, I am a snack with a crescent grin.",
        "I wear a bright peel from top to toe; find the fruit shaped like a bow.",
    ),
    "apple": (
        "A little red planet that fits in your hand, crunchy and sweet from orchard land.",
        "I may be green, red, or sunset bright; one crisp bite makes a juicy sound.",
        "Round little treasure from branch to table, find me if your hands are able.",
    ),
    "book": (
        "I speak without a voice and travel without feet, open my doors and many worlds meet.",
        "I have leaves that never grow on trees; turn them gently to catch the breeze.",
        "My spine stands still, my pages roam; I can take your mind far from home.",
    ),
    "keyboard": (
        "I have keys but open no door, a space inside yet no room or floor.",
        "Tap my tiny squares and thoughts appear; I turn silent fingers into words you hear.",
        "Letters sleep in rows on me, waking when your fingertips flee.",
    ),
    "mouse": (
        "I move a pointer but never point a hand, I click through windows at your command.",
        "Small on the desk, quick in the chase, I guide the arrow across the screen space.",
        "I have no whiskers, tail, or squeak; click me once when answers you seek.",
    ),
    "laptop": (
        "I fold like a book but glow like day, opening a world where ideas play.",
        "A screen above and keys below, I travel with you wherever you go.",
        "I sleep when closed and wakes with light, a portable brain for work and write.",
    ),
    "cell_phone": (
        "A pocket-sized window of glass and light, I buzz with voices day and night.",
        "I fit in your palm yet reach far away, carrying messages through the day.",
        "Tap on my face and worlds appear; I ring when someone wants you near.",
    ),
    "backpack": (
        "I ride on shoulders and swallow your day, carrying books and tools on the way.",
        "With straps for arms and pockets wide, your little supplies can hide inside.",
        "I follow to class without taking a seat, packed with treasures, zipped up neat.",
    ),
    "scissors": (
        "Two silver birds with beaks that meet, slicing paper clean and neat.",
        "I open, I close, with a careful bite; I cut a path through paper white.",
        "Twin blades dance when fingers guide, making shapes from side to side.",
    ),
    "clock": (
        "I chase the day in a circular race, with hands that move but leave no trace.",
        "I count your moments without a sound, ticking while the world spins round.",
        "I tell you hurry, pause, or stay; my moving hands divide the day.",
    ),
    "remote": (
        "I command from afar without leaving my place, changing channels with buttons on my face.",
        "Point me at screens and I quietly reign, sending invisible orders again and again.",
        "Small in the hand, powerful from the chair, I rule the screen through empty air.",
    ),
    "tv": (
        "A glowing wall where stories stream, I paint moving pictures like a dream.",
        "I sit and shine with scenes untold, bringing faraway worlds into the household.",
        "Faces and colors dance on my face; find the bright screen in its place.",
    ),
    "chair": (
        "I have legs but never walk away, waiting patiently for someone to stay.",
        "I hold you up when you need rest, with back and seat I do my best.",
        "Near desks and tables I quietly stand, ready to catch you on command.",
    ),
    "couch": (
        "I am a soft island where tired people land, wider than a chair and cozy as planned.",
        "I welcome more than one to sit, a living-room throne where cushions fit.",
        "Stretch out on me when the day is done; I am comfort built for everyone.",
    ),
    "bed": (
        "I hold your dreams when daylight ends, with pillows and blankets as quiet friends.",
        "At night I become a little cloud, where sleepy heads are safely allowed.",
        "I wait in the room where rest is kept, the place you return when you have slept.",
    ),
    "toothbrush": (
        "I wear tiny bristles in a tidy row, chasing away what teeth should not know.",
        "Morning and night I scrub and glide, keeping bright smiles clean inside.",
        "With paste as my partner I sweep and shine, guarding your grin one line at a time.",
    ),
}

FALLBACK_RIDDLES = (
    "I hide in plain sight with a useful role; solve my clue and make me your goal.",
    "No voice, no feet, yet I help every day; find what I am before time slips away.",
    "Look for the helper your room keeps near; bring it to the lens when the answer is clear.",
)


class RiddleGenerator:
    def __init__(self) -> None:
        self.provider = self._detect_provider()

    def _detect_provider(self) -> str:
        if settings.groq_api_key:
            return "groq"
        if settings.openai_api_key:
            return "openai"
        if settings.groq_api_key:
            return "groq"
        return "local"


    async def generate(self, hunt_object: HuntObject, environment: str) -> str:
        if self.provider == "openai":
            riddle = await self._generate_openai(hunt_object, environment)
            if riddle:
                return riddle

        if self.provider == "groq":
            riddle = await self._generate_groq(hunt_object, environment)
            if riddle:
                return riddle

        return self._generate_local(hunt_object)

    

    def _prompt(self, hunt_object: HuntObject, environment: str) -> str:
        hints = ", ".join(hunt_object.hints[:4])
        return (
            "Write a short riddle for a 10-year-old.\n"
            "Use simple English, vivid clues, and a playful tone.\n"
            "Make it 2 lines if possible, and keep it under 20 words.\n"
            "Do not use the object's name, category, or YOLO label.\n"
            "Describe the object by what it looks like, does, or where it is found.\n"
            f"Environment: {environment}\n"
            f"Object traits: {hints}\n"
            f"Answer object: {hunt_object.display_name}\n"
            "Output only the riddle."
    )

    async def _generate_openai(self, hunt_object: HuntObject, environment: str) -> str | None:
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=settings.openai_api_key)
            response = await client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You create concise riddles for a webcam scavenger hunt."},
                    {"role": "user", "content": self._prompt(hunt_object, environment)},
                ],
                temperature=0.9,
                max_tokens=80,
            )
            content = response.choices[0].message.content or ""
            return self._sanitize_riddle(content.strip(), hunt_object)
        except Exception:
            return None

    async def _generate_groq(self, hunt_object: HuntObject, environment: str) -> str | None:
        try:
            from groq import AsyncGroq

            client = AsyncGroq(api_key=settings.groq_api_key)
            response = await client.chat.completions.create(
                model=settings.groq_model,
                messages=[
                    {"role": "system", "content": "You create concise riddles for a webcam scavenger hunt."},
                    {"role": "user", "content": self._prompt(hunt_object, environment)},
                ],
                temperature=0.9,
                max_tokens=80,
            )
            content = response.choices[0].message.content or ""
            return self._sanitize_riddle(content.strip(), hunt_object)
        except Exception:
            return None

    def _generate_local(self, hunt_object: HuntObject) -> str:
        riddle = random.choice(POETIC_RIDDLES.get(hunt_object.id, FALLBACK_RIDDLES))
        return self._sanitize_riddle(riddle, hunt_object)

    def _sanitize_riddle(self, riddle: str, hunt_object: HuntObject) -> str:
        cleaned = " ".join(riddle.replace('"', "").replace("'", "").split())
        blocked_terms = {
            hunt_object.display_name.lower(),
            hunt_object.id.replace("_", " ").lower(),
            *hunt_object.yolo_labels,
        }
        for term in list(blocked_terms):
            blocked_terms.update(part for part in re.findall(r"[a-zA-Z0-9]+", term) if len(part) > 2)
        for term in sorted(blocked_terms, key=len, reverse=True):
            if not term:
                continue
            cleaned = re.sub(rf"\b{re.escape(term)}\b", "mystery object", cleaned, flags=re.IGNORECASE)
        return cleaned