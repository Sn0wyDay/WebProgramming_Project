"""Match fallback entries to recordings already verified in our catalog."""
from . import db
from .models import Album, LyricVersion, Song
from .providers import lrclib, review_matching


def verified_recording(song, album):
    if song.provider != 'lrclib':
        return None
    source_url = 'https://lrclib.net/api/get/' + song.external_id
    linked = db.session.scalars(
        db.select(Song).join(LyricVersion).where(
            Song.provider == 'musicbrainz', LyricVersion.source_url == source_url,
        ).distinct().limit(2)
    ).all()
    if linked:
        return linked[0] if len(linked) == 1 else None

    if not song.duration_ms or not song.title or not song.artist:
        return None
    candidates = db.session.execute(
        db.select(Song, Album).outerjoin(Album, Song.album_id == Album.id).where(
            Song.provider == 'musicbrainz',
            Song.duration_ms.between(song.duration_ms - 2000, song.duration_ms + 2000),
            Song.is_instrumental == song.is_instrumental,
        )
    )
    matches = []
    for candidate, release in candidates:
        if not release or not album:
            continue
        direct = (
            review_matching.same_title(song.title, candidate.title)
            and review_matching.same_artist(song.artist, [candidate.artist])
            and review_matching.same_title(album.title, release.title)
        )
        transposed = (
            song.external_id in lrclib.REVERSED_TITLE_ARTIST_IDS
            and review_matching.same_title(song.artist, candidate.title)
            and review_matching.same_artist(song.title, [candidate.artist])
        )
        if direct or transposed:
            matches.append(candidate)
            if len(matches) > 1:
                return None
    return matches[0] if matches else None
