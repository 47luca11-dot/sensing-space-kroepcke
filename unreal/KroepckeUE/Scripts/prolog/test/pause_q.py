# pause_q.py: Stand für den Pausetest (t.sh datei pause_q.py)
import unreal, spiel.kern as K
pr = K.modul('prolog'); PR = pr.PR; S = K.S; hm = K.modul('hud')
ka = PR.get('st_kanal', {})
def _st(c):
    try: return c.is_playing() if unreal.SystemLibrary.is_valid(c) else 'weg'
    except Exception as e: return 'weg'
print('Z pause', hm.H.get('pause'), 'hudphase', hm.H.get('phase'), 'phase', PR.get('phase'), 't', round(PR.get('t', 0), 2), 'dialog', PR.get('dialog') and PR['dialog']['i'],
      'stimmen', {k: _st(c) for k, c in ka.items()}, 'pausiert', PR.get('st_pausiert'), 'ui', S.get('ui_sperre'),
      'cursor', S['pc'].get_editor_property('show_mouse_cursor'), 'dil', round(unreal.GameplayStatics.get_global_time_dilation(S['welt']), 4))
