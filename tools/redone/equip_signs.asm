; Signs on things the hero cannot put on now. Assembled piece by piece by state.install.
bits 16
org ORIGIN
%macro farcall 2
    db 0x9a
    dw %2
..@%1: dw 0xffff
%endmacro
%macro wincall 1
    db 0x9a
..@%1: dw 0xffff, 0
%endmacro

%ifdef PIECE_DRAW ; ------------------------------------------------ the pack, floor and shop windows
; after the picture: si = top, di = left, [bp-8] = hdc, [bp-6] = item, [bp-0x0e] = the container
dw drawn, dropped
dw ..@weigh
dw ..@w_pen, ..@w_stock, ..@w_pick_a, ..@w_pick_b, ..@w_ring, ..@w_move, ..@w_line, ..@w_back_a, ..@w_back_b, ..@w_delete, ..@w_paint
drawn:
    pusha
    push es
    push si
    push di
    call usable
    pop di
    pop si
    jnc .fine
    push word 0
    push word 2
    push word 0                     ; red
    push word 0x00ff
wincall w_pen
    or ax, ax
    jz .fine
    mov cx, ax                      ; the pen, kept on the stack below
    push cx
    push word [bp - 8]
    push cx
wincall w_pick_a
    push ax                         ; the pen from before
    push word 5                     ; no brush
wincall w_stock
    push word [bp - 8]
    push ax
wincall w_pick_b
    push ax                         ; the brush from before
    lea bx, [di + 0x18 + 20]
    lea dx, [si + 19]
    push word [bp - 8]
    push bx
    push dx
    add bx, 13
    add dx, 13
    push bx
    push dx
wincall w_ring
    lea bx, [di + 0x18 + 22]
    lea dx, [si + 21]
    push word [bp - 8]
    push bx
    push dx
wincall w_move
    lea bx, [di + 0x18 + 30]
    lea dx, [si + 29]
    push word [bp - 8]
    push bx
    push dx
wincall w_line
    pop ax
    push word [bp - 8]
    push ax
wincall w_back_a
    pop ax
    push word [bp - 8]
    push ax
wincall w_back_b
wincall w_delete                    ; the pen is still on the stack
.fine:
    pop es
    popa
    mov [bp - 0x2a], di
    lea ax, [di + 0x50]
    jmp DRAWN_RETURN

usable:                             ; carry when the item is something to wear that would not go on
    mov bx, [bp - 6]
    mov bx, [bx]
    mov ax, [bx]                    ; al = category, ah = type
    or al, al
    jz .yes
    mov bx, [HERO]
    mov bx, [bx]
    mov cx, [bx + 0x24]
    lea si, [bx + 0x28]
    sub dx, dx                      ; places of this kind: dl = any, dh = one that can be used
.place:
    mov ah, [si]
    and ah, 0x7f
    lea di, [bx + 0x28 + 2 * 5]
    cmp si, di
    jne .named
    mov ah, 6                       ; the weapon hand: the game lets it take anything
.named:
    cmp ah, al
    jne .next
    mov dl, 1
    mov di, [si + 3]
    or di, di
    jz .free
    mov di, [di]
    mov ah, [di + 9]
    and ah, 6
    cmp ah, 4                       ; cursed: it stays where it is
    je .next
.free:
    mov dh, 1
.next:
    add si, 5
    loop .place
    or dl, dl
    jz .yes                         ; nothing to wear
    or dh, dh
    jz .no
    mov di, [bp - 6]
    mov di, [di]
    cmp al, 8
    jne .no_shield
    mov si, [bx + 0x35]             ; the weapon
    or si, si
    jz .weight
    mov si, [si]
    cmp byte [si + 1], 0x11
    je .no
    jmp .weight
.no_shield:
    cmp word [di], 0x1106           ; a two handed sword
    jne .weight
    cmp word [bx + 0x44], 0         ; the shield
    jne .no
.weight:                            ; what the hero has already is no question of weight
    mov si, [bp - 0x0e]
.owner:
    cmp si, bx
    je .yes
    mov si, [si + 0x0a]
    or si, si
    jz .stranger
    mov si, [si]
    jmp .owner
.stranger:
    push bp
    mov bp, sp
    sub sp, 8
    push bx
    mov si, [bp]
    push word [ss:si - 6]
    lea ax, [bp - 4]
    push ax
    lea ax, [bp - 8]
    push ax
farcall weigh, WEIGH
    pop bx
    mov cx, [bp - 4]
    mov si, [bp - 2]
    mov sp, bp
    pop bp
    add cx, [bx + 0x0c]
    adc si, [bx + 0x0e]
    mov ax, [bx + 0x14]
    mov dx, [bx + 0x16]
    shl ax, 1
    rcl dx, 1
    cmp dx, si
    jne .compare
    cmp ax, cx
.compare:
    ret                             ; carry = more than twice what the hero carries well
.no:
    stc
    ret
.yes:
    clc
    ret

dropped:                            ; something was put on or taken off: all signs again
    pusha
    push es
    cmp word [bp - 0x18], 0
    jne .all
    mov ax, [HERO]
    cmp [bp - 0x0a], ax
    jne .none
.all:
    mov cx, [WINDOWS_COUNT]
    jcxz .none
    mov si, WINDOWS
.window:
    push cx
    push word [si]
    push word 0
    push word 0
    push word 1
wincall w_paint
    pop cx
    add si, 0x11
    loop .window
.none:
    pop es
    popa
    mov bx, [HELD]
    jmp DROPPED_RETURN
%endif

%ifdef PIECE_REFUSE ; ---------------------------------------------- a bow in a hand
dw refuse
refuse:
    push bx
    mov bx, [bp + 0x0c]
    mov bx, [bx]
    mov ax, [bx]
    pop bx
    cmp al, 3
    jne .other
    cmp ah, 0x15
    jb .other
    cmp ah, 0x18
    ja .other
    mov ax, TEXT_BOW
    jmp REFUSE_RETURN
.other:
    mov ax, 0x268
    jmp REFUSE_RETURN
%endif
