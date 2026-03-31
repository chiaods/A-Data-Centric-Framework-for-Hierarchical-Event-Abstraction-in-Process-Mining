from src.context_based_event_abstraction.typing import AbstractedClassNames, AbstractedClasses


def apply(abstracted_classes: AbstractedClasses) -> AbstractedClassNames:
    # named_abstracted_classes = bidict()
    # singletons = extract_singletons(abstracted_classes)
    abstracted_class_names = []
    for abstracted_class in abstracted_classes:
        if abstracted_class:
            activities = {act for class_name in abstracted_class for act in class_name.split('@@')}
            abstracted_class = '@@'.join(sorted(list(activities)))
            # named_abstracted_classes[name] = frozenset(abstraction_class)
        abstracted_class_names.append(abstracted_class)
    return abstracted_class_names
