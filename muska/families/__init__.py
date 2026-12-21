"""Every family of the collection, in showcase order."""
from . import muska, kufi

FAMILIES = [muska, kufi]


def file_name(fam):
    """The family name without spaces: for file names and PostScript names."""
    return fam.FAMILY.replace(" ", "")
