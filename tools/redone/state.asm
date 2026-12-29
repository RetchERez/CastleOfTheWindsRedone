; Saved state of the Redone mods: 92 bytes in the unused part of a save's 128 byte header.
BITS 16
CPU 286
org ORIGIN
STATE_SIZE equ 0x5c
MAGIC      equ 0x5243
STATE_CLEAR equ 0x70                ; the last 16 bytes also hold choices made before a hero exists

%macro clear 0
    push ds
    pop es
    mov di, STATE
    mov cx, STATE_CLEAR / 2
    sub ax, ax
    cld
    rep stosw
    mov [STATE + 0x78], ax          ; Darkness: another game, another floor
    mov [STATE + 0x9a], ax          ; Time & Weather: the same
%endmacro

%ifdef PIECE_SAVE
dw write, loaded
dw hook_loaded
write:                              ; just before the header is written; di = file
    push di
    push si
    push es
    push ds
    pop es
    mov si, STATE
    lea di, [bp + WRITE_HEADER + 0x24]
    mov cx, STATE_SIZE / 2
    cld
    rep movsw
    pop es
    pop si
    pop di
    sub ax, ax
    push ax
    push ax
    push ax
    jmp WRITE_RETURN

loaded:                             ; the hero has been read; the header still lies in this routine's frame
    pusha
    push es
    clear
    lea si, [bp + READ_HEADER + 0x24]
    cmp word [si], MAGIC
    jne .old
    mov di, STATE
    mov cx, STATE_SIZE / 2
    rep movsw
.old:
    mov word [STATE], MAGIC
hook_loaded:
    nop
    nop
    nop
    pop es
    popa
    cmp byte [ICON_FLAG], 0
    jmp READ_RETURN
%endif

%ifdef PIECE_NEW
dw new
dw hook_new
new:                                ; a new hero has a dagger and a pack, and gets the first coins next
    pusha
    push es
    clear
    mov word [STATE], MAGIC
    pop es
    popa
%if PART = 1
    mov ax, 1500
%else
    mov word [BANK], 0x24f8         ; money waiting in the bank
%endif
hook_new:
    nop
    nop
    nop
    jmp NEW_RETURN
%endif
