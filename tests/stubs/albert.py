"""Test double for the parts of Albert's Python interface v5.0 the plugin uses."""

opened: list[str] = []


class PluginInstance:
    def __init__(self):
        pass


class IndexQueryHandler:
    def __init__(self):
        self.index = None

    def setIndexItems(self, items):
        self.index = items

    def rankItems(self, context):
        return []


class QueryContext:
    def __init__(self, query):
        self.query = query


class Item:
    pass


class IndexItem:
    def __init__(self, item, string):
        self.item, self.string = item, string


class Action:
    def __init__(self, id, text, callable):
        self.id, self.text, self.callable = id, text, callable


class Icon:
    @staticmethod
    def fileType(path):
        return ("fileType", path)


def openUrl(url):
    opened.append(url)
