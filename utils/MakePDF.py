from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate


class MakePDF:
    def __init__(self, title, lines):
        self.__title = title
        self.__lines = lines

    def generate(self):
        """Return the PDF bytes, with the title followed by one paragraph per line."""
        styles = getSampleStyleSheet()
        story = [Paragraph(escape(self.__title), styles["Title"])]
        story += [Paragraph(escape(line), styles["BodyText"]) for line in self.__lines]
        buffer = BytesIO()
        SimpleDocTemplate(buffer, title=self.__title).build(story)
        return buffer.getvalue()
