TASTEN=[]; MAUS=(0,0); EINMAL=[]
import spiel.kern as K
K.TEST["tasten"] = set(TASTEN); K.TEST["maus"] = tuple(MAUS); K.TEST["einmal"] |= set(EINMAL)
print("Test-Eingabe", K.TEST)
