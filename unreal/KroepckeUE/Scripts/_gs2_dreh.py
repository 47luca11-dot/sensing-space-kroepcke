import sys; S=sys.modules["spiel.kern"].S; S["yaw"]+=180.0; S["pitch"]=-4.0 if "pitch" in S else 0
