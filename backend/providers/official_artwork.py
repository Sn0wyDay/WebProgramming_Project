"""Label-published cover for an exact catalog track."""
from .musicbrainz import name_key

IU_SINGLE_COVER = 'https://edam-ent.com/_dev/data/smartEditor/9he1uerumk4bk8mm6ok.jpg'
IU_SINGLE_SOURCE = 'https://edam-ent.com/html/sub02/sub02_0201.php?bbsCode=b_notice02&idx=87&page=1&vType=view'


def find(track, album=None):
    if name_key(track['title']) not in ('이별로부터', 'unknownplanet'):
        return None
    if name_key(track['artist']) not in ('아이유', 'iu', 'iu아이유', '아이유iu'):
        return None
    if not (track['provider'] == 'lrclib' and track['external_id'] == '38740490') and (
        track['provider'] != 'musicbrainz' or not album
        or name_key(album) not in ('이별로부터', 'unknownplanet', 'unknownplanetsingle')
    ):
        return None
    return dict(image=IU_SINGLE_COVER, source_url=IU_SINGLE_SOURCE)
