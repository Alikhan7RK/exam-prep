"""Builds small Anki packages (.apkg) for the tests: a zip with an SQLite collection."""
import io
import json
import sqlite3
import zipfile

BASIC = 1001
BASIC_REVERSED = 1002
CLOZE = 1003

NOTE_TYPES = {
    str(BASIC): {'name': 'Basic', 'type': 0, 'flds': [{'name': 'Front'}, {'name': 'Back'}]},
    str(BASIC_REVERSED): {
        'name': 'Basic (and reversed card)',
        'type': 0,
        'flds': [{'name': 'Front'}, {'name': 'Back'}],
    },
    str(CLOZE): {'name': 'Cloze', 'type': 1, 'flds': [{'name': 'Text'}, {'name': 'Extra'}]},
}


def collection(notes, note_types=NOTE_TYPES):
    """An Anki collection database with `notes`: (note type id, [field, ...]) pairs."""
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE col (id integer primary key, models text not null)')
    db.execute('INSERT INTO col VALUES (1, ?)', (json.dumps(note_types),))
    db.execute(
        'CREATE TABLE notes (id integer primary key, guid text, mid integer, mod integer, '
        'usn integer, tags text, flds text, sfld text, csum integer, flags integer, data text)'
    )
    for number, (mid, fields) in enumerate(notes, start=1):
        db.execute(
            'INSERT INTO notes VALUES (?, ?, ?, 0, 0, "", ?, ?, 0, 0, "")',
            (number, f'guid{number}', mid, '\x1f'.join(fields), fields[0]),
        )
    db.commit()
    data = db.serialize()
    db.close()
    return data


def apkg(notes, name='collection.anki2', media=True):
    """The bytes of an .apkg holding `notes` (and, like real exports, a media file)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, collection(notes))
        if media:
            archive.writestr('media', json.dumps({'0': 'cell.png'}))
            archive.writestr('0', b'\x89PNG not really an image')
    return buffer.getvalue()


# The committed fixture, decks/tests/fixtures/biology.apkg, is apkg(SAMPLE_NOTES).
SAMPLE_NOTES = [
    (BASIC, ['Osmosis', 'Water moving across a <b>membrane</b>']),
    (BASIC, ['<div>What does DNA stand for?</div>', 'Deoxyribonucleic&nbsp;acid']),
    (BASIC_REVERSED, ['Mitosis', 'Cell division<br>into two cells']),
    (BASIC, ['<img src="cell.png">', '[sound:cell.mp3]']),  # media only: skipped
    (CLOZE, ['The {{c1::nucleus}} holds the DNA', '']),  # cloze: skipped
]
