; Rebalanced: attributes count when a level is gained or lost, and a new level heals drained attributes.
BITS 16
CPU 286
org ORIGIN

dw gain_hp, gain_mana, lose_hp, lose_mana, new_level, restore.effect_selector, new_level.cost_selector

%include "attributes.inc"
bonus hp_bonus, 8, 56, 4
bonus mana_bonus, 12, 64, 3

gain_hp:
    mov al, [CONSTITUTION]
    cbw
    call hp_bonus
    add di, ax
    cmp di, 1
    jge .done
    mov di, 1
.done:
    jmp GAIN_HP_RETURN

gain_mana:
    mov al, [INTELLIGENCE]
    cbw
    call mana_bonus
    add [bp - 6], ax
    jmp GAIN_MANA_RETURN

lose_hp:
    mov al, [CONSTITUTION]
    cbw
    call hp_bonus
    test ax, ax
    jle .done                       ; low attributes never cost extra, as in the original
    add si, ax
.done:
    jmp LOSE_HP_RETURN

lose_mana:
    mov al, [INTELLIGENCE]
    cbw
    call mana_bonus
    test ax, ax
    jle .done
    add di, ax
.done:
    jmp LOSE_MANA_RETURN

new_level:
    mov si, 0x6e                    ; the game's own four "restore attribute" effects
.next:
    push si
    call restore
    inc si
    cmp si, 0x71
    jbe .next
db 0x9a
    dw COST_ROUTINE
.cost_selector: dw 0xffff
    jmp NEW_LEVEL_RETURN

restore:                            ; effect number on the stack
    push bp
    mov bp, sp
    push word [bp + 4]
    push word 1
    push word 0
    push word 0
    push word 0
    push word 1
db 0x9a
    dw EFFECT_ROUTINE
.effect_selector: dw 0xffff
    pop bp
    ret 2
