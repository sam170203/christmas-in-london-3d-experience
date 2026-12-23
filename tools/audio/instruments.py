"""Every instrument used by the scores. All sources are CC0 / CC-BY, see README."""
from functools import lru_cache
from lib.sampler import Inst

V = 'VSCO-2-CE/'
C = 'VCSL/'
N = r'(?P<note>[A-G][#b]?-?\d)'

DEFS = dict(
    piano=dict(pattern='SalamanderGrandPiano/Samples/*v*.flac', rx=r'^' + N + r'v(?P<vel>\d+)\.', layers=[str(i) for i in range(1, 15)], dyn=30, tune=False, rel=.22, even=.6, octave=0),
    steinway=dict(pattern=C + 'Chordophones/Zithers/Grand Piano, Steinway B/Sus/*.wav', rx=r'_' + N + r'_vl(?P<vel>\d)', layers=['2', '3', '4'], dyn=28, tune=False, rel=.22),
    upright=dict(pattern=C + 'Chordophones/Zithers/Upright Piano, Knight/Sustains/*.wav', rx=r'vl(?P<vel>\d)_rr\d_' + N, layers=['1', '2', '3'], dyn=24, tune=False, rel=.25),
    vibes=dict(pattern=C + 'Idiophones/Struck Idiophones/Vibraphone/Soft Mallets/*.wav', rx=r'soft_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], dyn=24, rel=.35),
    bass=dict(pattern='karoryfer.meatbass/Samples/pizz/*.wav', rx=r'^(?P<note>[a-g][#b]?\d)_vl(?P<vel>\d)_rr\d', layers=['1', '2', '3', '4'], dyn=18, rel=.09),
    harp=dict(pattern=C + 'Chordophones/Composite Chordophones/Concert Harp/KSHarp*.wav', rx=r'KSHarp_' + N + r'_(?P<vel>mf|f)', layers=['mf', 'f'], dyn=26, rel=1.0),
    violins=dict(pattern=V + 'Strings/Violin Section/susVib/*.wav', rx=r'susVib_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], kind='sustain', dyn=24, rel=.32),
    violas=dict(pattern=V + 'Strings/Viola Section/susvib/*.wav', rx=r'susvib_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], kind='sustain', dyn=24, rel=.32),
    celli=dict(pattern=V + 'Strings/Cello Section/susvib/*.wav', rx=r'susvib_' + N + r'_v(?P<vel>\d)', layers=['1', '3'], kind='sustain', dyn=24, rel=.34),
    basses=dict(pattern=V + 'Strings/Solo Contrabass/SusVib/*.wav', rx=r'SusVib_' + N + r'_v(?P<vel>\d)', layers=['1', '3'], kind='sustain', dyn=22, rel=.3),
    violins_sp=dict(pattern=V + 'Strings/Violin Section/Spic/*.wav', rx=r'Spic_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], dyn=20, rel=.3),
    violas_sp=dict(pattern=V + 'Strings/Viola Section/spic/*.wav', rx=r'spic_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], dyn=20, rel=.3),
    celli_sp=dict(pattern=V + 'Strings/Cello Section/spic/*.wav', rx=r'spic_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], dyn=20, rel=.3),
    violins_pz=dict(pattern=V + 'Strings/Violin Section/Pizz/*.wav', rx=r'Pizz_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], dyn=20, rel=.4),
    violas_pz=dict(pattern=V + 'Strings/Viola Section/pizz/*.wav', rx=r'[pP]izz_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], dyn=20, rel=.4),
    celli_pz=dict(pattern=V + 'Strings/Cello Section/pizzT/*.wav', rx=r'pizzT_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], dyn=20, rel=.5),
    violins_tr=dict(pattern=V + 'Strings/Violin Section/Trem/*.wav', rx=r'Trem_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], kind='sustain', dyn=24, rel=.3),
    violin=dict(pattern=V + 'Strings/Solo Violin/Arco Vib/*.wav', rx=r'ArcoVib_' + N + r'_(?P<vel>p|f)', layers=['p', 'f'], kind='sustain', dyn=20, rel=.16),
    horns=dict(pattern=V + 'Brass/F Horn/sus/*.wav', rx=r'sus_' + N + r'_v(?P<vel>\d)', layers=['1', '2', '3'], kind='sustain', dyn=24, rel=.2),
    trumpet=dict(pattern=V + 'Brass/Trumpet/sus/*.wav', rx=r'sus_' + N + r'_v(?P<vel>\d)', layers=['1', '3'], kind='sustain', dyn=22, rel=.14),
    trumpet_vib=dict(pattern=V + 'Brass/Trumpet/susvib/*.wav', rx=r'susvib_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], kind='sustain', dyn=22, rel=.14),
    trumpet_mute=dict(pattern=V + 'Brass/Trumpet/harmonM-sus/*.wav', rx=r'sus_' + N + r'_v(?P<vel>\d)', layers=['1', '3'], kind='sustain', dyn=20, rel=.12),
    trombone=dict(pattern=V + 'Brass/Tenor Trombone/sus/*.wav', rx=r'sus_' + N + r'_v(?P<vel>\d)', layers=['1', '2', '3'], kind='sustain', dyn=22, rel=.16),
    tuba=dict(pattern=V + 'Brass/Tuba/sus/*.wav', rx=r'sus_' + N + r'_v(?P<vel>\d)', layers=['1', '2', '3'], kind='sustain', dyn=22, rel=.16),
    flute=dict(pattern=V + 'Woodwinds/Flute/susvib/*.wav', rx=r'susvib_' + N, layers=['x'], kind='sustain', dyn=20, rel=.16),
    oboe=dict(pattern=V + 'Woodwinds/Oboe/Vib/*.wav', rx=r'Vib_' + N + r'_v(?P<vel>\d)', layers=['1', '3'], kind='sustain', dyn=20, rel=.14),
    clarinet=dict(pattern=V + 'Woodwinds/Clarinet/susLong/*.wav', rx=r'susLong_' + N + r'_v(?P<vel>\d)', layers=['1', '2', '3'], kind='sustain', dyn=22, rel=.12),
    bassoon=dict(pattern=V + 'Woodwinds/Bassoon/vib/*.wav', rx=r'Bassoon_' + N + r'_v(?P<vel>\d)', layers=['1', '2'], kind='sustain', dyn=20, rel=.14),
    sax=dict(pattern='karoryfer.weresax/Samples/alto/*_dnm.wav', rx=r'^(?P<note>[a-g][#b]?\d)_(?P<vel>p|f)_', layers=['p', 'f'], kind='sustain', dyn=18, rel=.12),
    organ=dict(pattern=C + "Aerophones/Edge-blown Aerophones/Renaissance Organ/Full/*.wav", rx=r'Room_' + N, layers=['x'], kind='sustain', dyn=8, rel=.07),
    organ8=dict(pattern=C + "Aerophones/Edge-blown Aerophones/Renaissance Organ/8'/*.wav", rx=r'Room_' + N, layers=['x'], kind='sustain', dyn=8, rel=.07),
    organ4=dict(pattern=C + "Aerophones/Edge-blown Aerophones/Renaissance Organ/4'/*.wav", rx=r'Room_' + N, layers=['x'], kind='sustain', dyn=8, rel=.07),
    glock=dict(pattern=C + 'Idiophones/Struck Idiophones/Glockenspiel/*.wav', rx=r'^' + N + r'_(?P<vel>\w+?)1', layers=['quiet', 'medium', 'loud'], dyn=24, rel=1.2),
    chimes=dict(pattern=C + 'Idiophones/Struck Idiophones/Hand Chimes/*.wav', rx=r'sus_' + N, layers=['x'], dyn=20, rel=.5),
    tubular=dict(pattern=C + 'Idiophones/Struck Idiophones/Tubular Bells 1/*.wav', rx=r'chimes_' + N + r'_(?P<vel>pp|p|f|ff)_', layers=['pp', 'p', 'f', 'ff'], dyn=20, rel=1.5, tune=False),
)


@lru_cache(None)
def get(name):
    return Inst(name, **DEFS[name])

DEFS.update(
    basses_sp=dict(pattern=V + 'Strings/Solo Contrabass/Spic/*.wav', rx=r'Spic_' + N + r'_v(?P<vel>\d)', layers=['1', '3'], dyn=20, rel=.3),
    basses_pz=dict(pattern=V + 'Strings/Solo Contrabass/Pizz/*.wav', rx=r'Pizz_' + N + r'_v(?P<vel>\d)', layers=['1', '3'], dyn=20, rel=.6),
    celesta=dict(pattern='baked/celesta/*_v*.wav', rx=r'^' + N + r'_v(?P<vel>\d)', layers=['1', '2'], dyn=24, tune=False, rel=.5, octave=0),
)
DEFS['upright']['layers'] = ['1', '2']
DEFS['glock']['pattern'] = C + 'Idiophones/Struck Idiophones/Glockenspiel/*.wav'
DEFS['glock']['rx'] = r'glock_(?P<vel>soft|medium|loud)_' + N
DEFS['glock']['layers'] = ['soft', 'medium', 'loud']


def bake():
    from lib.kit import bake_sf
    bake_sf('celesta', 8, 60, 108, 3, (40, 90), 2.5, 2.5)


bake()
