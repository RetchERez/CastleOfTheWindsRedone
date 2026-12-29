; Tells the audio module where the mods leave their sounds. The state holds four slots at 0x88 (a sound
; number, 0 = none), the weather at 0x8c and the time of day at 0x8d; the module reads them by itself.
BITS 16
CPU 286
org ORIGIN
dw title
title:                              ; the bridge's own title event, now with an address
    mov bx, 1
    mov si, STATE + 0x88
    jmp TITLE_RETURN
