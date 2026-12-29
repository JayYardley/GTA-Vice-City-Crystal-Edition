"""The remappable rows, in menu order, and the [Controls] section of CrystalHD.ini.
Action numbers index the game's own action table (names at 0x2C7168); actions the game declares as '@other' follow
automatically, so each row only lists the base ones."""
# (set, key, menu label, group for swapping (0 = may share a button), [actions])
ROWS = [
    (0, 'FootFire', 'Fire / attack', 1, [0]),
    (0, 'FootAim', 'Aim / target', 1, [13]),
    (0, 'FootSprint', 'Sprint', 1, [9]),
    (0, 'FootJump', 'Jump', 1, [7]),
    (0, 'FootCrouch', 'Crouch', 1, [8]),
    (0, 'FootEnterExit', 'Enter / exit vehicle', 1, [10]),
    (0, 'FootNextWeapon', 'Next weapon', 1, [2, 17]),
    (0, 'FootPrevWeapon', 'Previous weapon', 1, [1, 18]),
    (0, 'FootHolster', 'Holster weapon', 1, [3]),
    (0, 'FootPickUp', 'Pick up', 1, [4]),
    (0, 'FootCamera', 'Change camera', 1, [11]),
    (0, 'FootCameraBehind', 'Camera behind you', 1, [12]),
    (0, 'FootLookBehind', 'Look behind', 1, [14]),
    (0, 'FootPhone', 'Answer phone', 0, [132]),
    (0, 'SniperZoomIn', 'Sniper zoom in', 2, [20]),
    (0, 'SniperZoomOut', 'Sniper zoom out', 2, [21]),
    (1, 'CarAccelerate', 'Accelerate', 3, [25]),
    (1, 'CarBrake', 'Brake / reverse', 3, [26]),
    (1, 'CarHandbrake', 'Handbrake', 3, [27]),
    (1, 'CarFire', 'Drive-by / fire', 3, [24]),
    (1, 'CarHorn', 'Horn', 3, [37]),
    (1, 'CarRadio', 'Radio station', 3, [32]),
    (1, 'CarSideMission', 'Side mission', 3, [38]),
    (1, 'CarSpecial', 'Tank / firetruck fire', 0, [45]),
    (1, 'BikeView', 'Bike wheelie view', 0, [61]),
    (2, 'AirThrottleUp', 'Throttle up', 4, [74]),
    (2, 'AirThrottleDown', 'Throttle down', 4, [75]),
    (2, 'AirGuns', 'Guns', 4, [73]),
    (2, 'AirRockets', 'Rockets', 4, [79]),
    (2, 'AirRadio', 'Radio station', 4, [82]),
    (2, 'AirSideMission', 'Side mission', 4, [81]),
]
SETS = ['On Foot', 'Vehicle', 'Aircraft']
# control number (= index into the pad state) -> (name in the menu, name in the ini)
BUTTONS = {18: ('A', 'A'), 19: ('B', 'B'), 16: ('X', 'X'), 17: ('Y', 'Y'), 7: ('Black', 'Black'), 5: ('White', 'White'),
           4: ('Left trigger', 'LT'), 6: ('Right trigger', 'RT'), 8: ('D-pad up', 'Up'), 9: ('D-pad down', 'Down'),
           10: ('D-pad left', 'Left'), 11: ('D-pad right', 'Right'), 20: ('Left stick click', 'LS'),
           21: ('Right stick click', 'RS'), 15: ('Back', 'Back')}
WIDTH = 7      # every value is padded to this, so the section never changes length


def template():
    """the section with every row on Default, and where each row's value starts"""
    t = (b'; Anti-aliasing. 0 = off, 1 = on (smoother edges, lower frame rate).\r\n'
         b'; Also set in Crystal Config > Graphics. 480p always has it.\r\n'
         b'AntiAliasing=')
    aa = len(t)
    t += (b'0\r\n'
         b'; Experimental over-the-shoulder view and aiming on the closest zoom. 0 = off, 1 = on.\r\n'
         b'; Needs ModernCamera=1. Also set in Crystal Config > Camera.\r\n'
         b'ShoulderCamera=')
    ots = len(t)
    t += b'0\r\n'
    t += b'; Gentle aim assist while aiming over the shoulder with LT: 00 (off) to 10. Camera tab.\r\nAimAssist='
    asst = len(t)
    t += b'04\r\n'
    t += b"; Aiming reticle: 0 = the game's, 1 = dot, 2 = crystal. Also in Crystal Config > Screen.\r\nReticle="
    ret = len(t)
    t += b'2\r\n'
    aim = []
    for text, key, val in ((b'Scope and first-person aim on the right stick (ModernCamera=1). Also in Camera.\r\n'
                            b'; Aim speed in percent: 030 to 270, steps of 10.', b'AimSensitivity=', b'040'),
                           (b'Aim smoothing: 00 (off) to 10.', b'AimSmoothing=', b'05'),
                           (b'Aim acceleration while the stick is held fully: 00 (off) to 10.', b'AimAcceleration=', b'03')):
        t += b'; ' + text + b'\r\n' + key
        aim.append(len(t))
        t += val + b'\r\n'
    trl = []
    for text, key in ((b'Trails part: brighter ambient lighting. 1 = on, 0 = off (Graphics).', b'TrailsLighting='),
                      (b'Trails part: colour boost. 1 = on, 0 = off.', b'TrailsColour='),
                      (b'Trails part: motion blur and ghosting (costs frame rate). 1 = on, 0 = off.', b'TrailsBlur=')):
        t += b'; ' + text + b'\r\n' + key
        trl.append(len(t))
        t += b'0\r\n' if key == b'TrailsBlur=' else b'1\r\n'
    cheat = []
    for text, key, val in ((b'In-game cheat menu, opened by clicking both sticks. 0 = off, 1 = on.', b'CheatMenu=', b'0'),
                           (b'Cheat menu place (percent of the screen) and size (percent).', b'CheatMenuX=', b'+00'),
                           (None, b'CheatMenuY=', b'+00'), (None, b'CheatMenuSize=', b'100')):
        t += (b'; ' + text + b'\r\n' if text else b'') + key
        cheat.append(len(t))
        t += val + b'\r\n'
    counter = []
    for text, key, val in ((b'Frame rate and memory counter. 0 = off, 1 = basic, 2 = advanced.', b'Counter=', b'0'),
                           (b'Counter place (percent of the screen) and size (percent).', b'CounterX=', b'+00'),
                           (None, b'CounterY=', b'+00'), (None, b'CounterSize=', b'100')):
        t += (b'; ' + text + b'\r\n' if text else b'') + key
        counter.append(len(t))
        t += val + b'\r\n'
    t += b'; The spot saved in the cheat menu (Experimental), x,y,z in tenths of a metre.\r\nTeleportSpot='
    spot = len(t)
    t += b'+00000,+00000,+00000\r\n'
    t += (b'[Controls]\r\n'
         b'; Controller mapping, also set in Crystal Config > Controls.\r\n'
         b"; Default = the game's own button. Or: A B X Y Black White LT RT\r\n"
         b'; Up Down Left Right (D-pad), LS RS (stick clicks) or Back.\r\n')
    where = []
    head = ['On foot', 'Vehicle', 'Aircraft']
    for s, key, label, grp, acts in ROWS:
        note = ' (ModernCamera=0; Modern zooms with the left stick)' if acts[0] in (20, 21) else ''
        t += ('; %s: %s%s.\r\n%s=' % (head[s], label.lower(), note, key)).encode()
        where.append(len(t))
        t += b'Default\r\n'
    return t, where, aa, ots, trl, cheat, aim, counter, spot, asst, ret


def header():
    t, where, aa, ots, trl, cheat, aim, counter, spot, asst, ret = template()
    c = lambda s: '"%s"' % s.replace('\\', '\\\\').replace('"', '\\"').replace('\r', '\\r').replace('\n', '\\n')
    out = ['/* made by controls_gen.py - do not edit */', '#define AA_AT %d' % aa, '#define OTS_AT %d' % ots, 'static const unsigned short TRL_AT[3] = { %d, %d, %d };' % tuple(trl), 'static const unsigned short AIM_AT[3] = { %d, %d, %d };' % tuple(aim), 'static const unsigned short CHEAT_AT[4] = { %d, %d, %d, %d };' % tuple(cheat), 'static const unsigned short CNT_AT[4] = { %d, %d, %d, %d };' % tuple(counter), '#define SPOT_AT %d' % spot, '#define ASST_AT %d' % asst, '#define RET_AT %d' % ret, '#define NROWS %d' % len(ROWS), '#define TPL_LEN %d' % len(t),
           'static const char TPL[] = %s;' % c(t.decode()),
           'static const struct { unsigned char set, group, n, act[2]; unsigned short at; const char *key, *label; } ROW[NROWS] = {']
    for (s, key, label, grp, acts), at in zip(ROWS, where):
        out.append('    { %d, %d, %d, { %d, %d }, %d, "%s=", "%s" },' % (s, grp, len(acts), acts[0], acts[-1], at, key, label))
    out.append('};')
    out.append('static const char *const BTN_NAME[24] = {%s};' % ', '.join('"%s"' % BUTTONS[i][0] if i in BUTTONS else '0' for i in range(24)))
    out.append('static const char *const BTN_INI[24] = {%s};' % ', '.join('"%s"' % BUTTONS[i][1] if i in BUTTONS else '0' for i in range(24)))
    return '\n'.join(out) + '\n'
