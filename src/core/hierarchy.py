import threading
import networkx as nx

# ToDo
class Hierarchy:
    _thread_local = threading.local()

    class ActivityHierarchy(nx.DiGraph):
        pass
        # it is a graph with levels (like a tree but not really since a leave can derived form two upper parts
        # a node has a label (acitivty name)
        # intended functionality: when I input a name with level, give me the label of direct subsequent leaves
        # intended functionatliy: when I input levle, give me the activities at that level

    class LogHierarchy():
        pass
        # just a list of logs


    def __init__(self):
        pass
        # not sure yet what I want to do in this class
        # however, would be good that given a levle, return me the corresponding levels of activites (from activity hierarhcy) and log
        # other intermediate results can be saved (using class collector which collect results per loop, while the herarhcy is the collection of all loops) during experiments
        # so, given experiment enrivnment, it also save result collectors and put them as a list of hierarhcy
