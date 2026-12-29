; Rebalanced: the same attribute rules when an attribute changes (potions, drains, rings, a new character).
; SI = attribute value, [bp + 6] = -1 to take the bonus away, 1 to give it.
BITS 16
CPU 286
org ORIGIN

dw strength, intelligence, constitution, dexterity, capacity

%include "attributes.inc"
bonus damage_bonus, 10, 60, 4
bonus mana_bonus, 12, 64, 3
bonus hp_bonus, 8, 56, 4
bonus hit_bonus, 8, 60, 1
bonus defense_bonus, 8, 56, 1

strength:
    mov ax, si
    call damage_bonus
    jmp STRENGTH_RETURN             ; times sign, into melee damage

intelligence:
    mov bx, [bp + 6]
    mov ax, si
    call mana_bonus
    jmp INTELLIGENCE_RETURN         ; times sign and level, into mana

constitution:
    mov ax, si
    call hp_bonus
    imul word [LEVEL]
    imul word [bp + 6]
    add [HP_MAX], ax
    add [HP], ax
    cmp word [bp + 6], 1
    jne .done
    cmp word [HP_MAX], 0
    jle .done
    cmp word [HP], 0
    jg .done
    mov word [HP], 1                ; losing Constitution weakens, but does not kill by itself
.done:
    jmp CONSTITUTION_RETURN

dexterity:
    mov bx, [bp + 6]
    cmp si, 32
    jl .low
    mov ax, si
    call defense_bonus
    imul bx
    add [DEFENSE], ax
    mov ax, si
    call hit_bonus
    imul bx
    add [HIT], ax
    jmp DEXTERITY_RETURN
.low:                               ; as in the original
    lea ax, [si - 32]
    imul bx
    add [HIT], ax
    add [DEFENSE], ax
    jmp DEXTERITY_RETURN

capacity:                           ; SI = Strength, 32 or more: 25 kg, plus 0.5 kg per point over 32,
    lea ax, [si - 32]               ; or the original 1 kg per point over 48 where that is more
    mov cx, 500
    mul cx
    mov bx, ax
    lea ax, [si - 48]
    test ax, ax
    jle .half
    mov cx, 1000
    mul cx
    cmp ax, bx
    jae .done
.half:
    mov ax, bx
.done:
    xor dx, dx
    add ax, 25000
    adc dx, 0
    jmp CAPACITY_RETURN
