; WASD Controls: every typed letter is changed on its way in, so walking, running and "which direction?" all follow.
BITS 16
CPU 286
org ORIGIN
%ifdef PIECE_KEYS
dw key
key:
    push si
    push bx
    mov si, pairs
.next:
    mov bx, [cs:si]
    inc si
    inc si
    or bl, bl
    jz .done
    cmp [bp + 6], bl
    jne .next
    cmp byte [bp + 7], 0
    jne .done
    mov [bp + 6], bh
.done:
    pop bx
    pop si
    cmp word [PROMPT], 0
    jmp KEY_RETURN
pairs: db PAIRS, 0, 0
    db "WASD Controls 1", 0
%endif
