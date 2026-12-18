from dataclasses import dataclass


@dataclass(frozen=True)
class HuntObject:
    id: str
    display_name: str
    yolo_labels: tuple[str, ...]
    hints: tuple[str, ...]


OBJECTS: dict[str, HuntObject] = {
    "bottle": HuntObject(
        id="bottle",
        display_name="Bottle",
        yolo_labels=("bottle",),
        hints=("holds water", "stands upright", "has a cap or opening"),
    ),
    "cup": HuntObject(
        id="cup",
        display_name="Cup",
        yolo_labels=("cup",),
        hints=("can hold a drink", "has an open top", "sits on a desk"),
    ),
    "bowl": HuntObject(
        id="bowl",
        display_name="Bowl",
        yolo_labels=("bowl",),
        hints=("holds snacks or food", "has a round open top", "often lives in a kitchen"),
    ),
    "spoon": HuntObject(
        id="spoon",
        display_name="Spoon",
        yolo_labels=("spoon",),
        hints=("helps with soup or cereal", "has a small rounded scoop", "belongs near plates"),
    ),
    "fork": HuntObject(
        id="fork",
        display_name="Fork",
        yolo_labels=("fork",),
        hints=("has little prongs", "helps pick up food", "rests near a plate"),
    ),
    "banana": HuntObject(
        id="banana",
        display_name="Banana",
        yolo_labels=("banana",),
        hints=("is curved", "can be peeled", "is a quick yellow snack"),
    ),
    "apple": HuntObject(
        id="apple",
        display_name="Apple",
        yolo_labels=("apple",),
        hints=("is a round fruit", "fits in one hand", "makes a crunchy snack"),
    ),
    "book": HuntObject(
        id="book",
        display_name="Book",
        yolo_labels=("book",),
        hints=("has pages", "can teach stories or facts", "opens and closes"),
    ),
    "keyboard": HuntObject(
        id="keyboard",
        display_name="Keyboard",
        yolo_labels=("keyboard",),
        hints=("has keys but no locks", "has a space but no room", "helps type words"),
    ),
    "mouse": HuntObject(
        id="mouse",
        display_name="Computer Mouse",
        yolo_labels=("mouse",),
        hints=("clicks without speaking", "moves a pointer", "rests beside a keyboard"),
    ),
    "laptop": HuntObject(
        id="laptop",
        display_name="Laptop",
        yolo_labels=("laptop",),
        hints=("folds shut", "has a screen and keys", "travels like a computer notebook"),
    ),
    "cell_phone": HuntObject(
        id="cell_phone",
        display_name="Cell Phone",
        yolo_labels=("cell phone",),
        hints=("fits in a pocket", "rings or buzzes", "shows messages on glass"),
    ),
    "backpack": HuntObject(
        id="backpack",
        display_name="Bag or Backpack",
        yolo_labels=("backpack", "handbag", "suitcase"),
        hints=("carries supplies", "has straps or handles", "goes to class or travel"),
    ),
    "scissors": HuntObject(
        id="scissors",
        display_name="Scissors",
        yolo_labels=("scissors",),
        hints=("has two sharp friends", "cuts paper", "opens and closes with fingers"),
    ),
    "clock": HuntObject(
        id="clock",
        display_name="Clock",
        yolo_labels=("clock",),
        hints=("keeps time", "has hands or digits", "tells you when to hurry"),
    ),
    "remote": HuntObject(
        id="remote",
        display_name="Remote",
        yolo_labels=("remote",),
        hints=("controls from far away", "has many buttons", "often points at a screen"),
    ),
    "tv": HuntObject(
        id="tv",
        display_name="TV",
        yolo_labels=("tv",),
        hints=("shows moving pictures", "often faces a sofa", "uses a remote friend"),
    ),
    "chair": HuntObject(
        id="chair",
        display_name="Chair",
        yolo_labels=("chair",),
        hints=("waits for someone to sit", "has legs but does not walk", "often stays near a desk"),
    ),
    "couch": HuntObject(
        id="couch",
        display_name="Couch",
        yolo_labels=("couch",),
        hints=("is made for relaxing", "can seat more than one person", "often lives in a living room"),
    ),
    "bed": HuntObject(
        id="bed",
        display_name="Bed",
        yolo_labels=("bed",),
        hints=("is used for sleeping", "has pillows or blankets", "belongs in a bedroom"),
    ),
    "toothbrush": HuntObject(
        id="toothbrush",
        display_name="Toothbrush",
        yolo_labels=("toothbrush",),
        hints=("has bristles", "starts or ends the day", "keeps teeth clean"),
    ),
}


ENVIRONMENTS: dict[str, tuple[str, ...]] = {
    "home": (
        "bottle",
        "cup",
        "book",
        "keyboard",
        "mouse",
        "laptop",
        "cell_phone",
        "backpack",
        "clock",
        "remote",
        "toothbrush",
    ),
    "kitchen": (
        "bottle",
        "cup",
        "bowl",
        "spoon",
        "fork",
        "banana",
        "apple",
    ),
    "living_room": (
        "book",
        "cell_phone",
        "remote",
        "tv",
        "chair",
        "couch",
        "clock",
        "cup",
    ),
    "classroom": (
        "bottle",
        "cup",
        "book",
        "keyboard",
        "mouse",
        "laptop",
        "cell_phone",
        "backpack",
        "scissors",
        "clock",
    ),
    "office": (
        "bottle",
        "cup",
        "book",
        "keyboard",
        "mouse",
        "laptop",
        "cell_phone",
        "backpack",
        "scissors",
        "clock",
    ),
}


def get_environment_objects(environment: str) -> list[HuntObject]:
    object_ids = ENVIRONMENTS.get(environment.lower(), ENVIRONMENTS["home"])
    return [OBJECTS[object_id] for object_id in object_ids]


def labels_for_object(object_id: str) -> set[str]:
    return {label.lower() for label in OBJECTS[object_id].yolo_labels}


def all_yolo_labels() -> set[str]:
    labels: set[str] = set()
    for hunt_object in OBJECTS.values():
        labels.update(label.lower() for label in hunt_object.yolo_labels)
    return labels
