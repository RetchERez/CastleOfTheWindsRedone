; Named treasures: one lies on certain new floors, and every boss carries its own. One source, assembled for each segment (PIECE).
BITS 16
CPU 286
org ORIGIN

%macro farcall 2
    db 0x9a
    dw %2
..@%1: dw 0xffff
%endmacro

%ifdef PIECE_FLOORS ; ---------------------------------------------- in the segment that builds floors
struc t                             ; as treasures.py writes it
.boss:   resb 1                     ; 0 = lies on a floor, 1 = a boss has it
.key:    resb 1                     ; the floor, or the kind of the boss
.cat:    resb 1
.type:   resb 1
.price:  resw 1
.name:   resw 1
.count:  resb 1
.list:                              ; kind of bonus, amount
endstruc

dw h_filled, e_boss
dw ..@make_call, ..@add_call, ..@name_call, ..@rand_call, ..@append_call, ..@walk_call, ..@print_call

h_filled:                           ; a new floor has its monsters, things and traps
    pusha
    push es
    mov dl, 0
    mov dh, [FLOOR]
    call search
    jz .none
    call place
.none:
    pop es
    popa
    and byte [FLAGS], 0x7f
    jmp FILLED_RETURN

e_boss:                             ; far: al = the kind of a boss -> ax = its treasure, or 0
    push bx
    mov dl, 1
    mov dh, al
    call search
    mov ax, 0
    jz .none
    call make
.none:
    pop bx
    retf

search:                             ; dl, dh = boss and key -> cs:bx, zero flag when there is none
    mov si, treasures
.next:
    mov bx, [cs:si]
    or bx, bx
    jz .out
    inc si
    inc si
    cmp [cs:bx + t.boss], dx
    jne .next
    or bx, bx
.out:
    ret

make:                               ; cs:bx = a treasure -> ax = the item, or 0
    push bp
    mov bp, sp
    sub sp, 40
    push si
    push di
    push es
    push bx
    push word 10
    sub ah, ah
    mov al, [cs:bx + t.cat]
    push ax
    mov al, [cs:bx + t.type]
    push ax
    push word 0x41                  ; exactly this one, without luck or curse
farcall make_call, MAKER
    pop bx
    or ax, ax
    jnz .made
    jmp .out
.made:
    mov si, ax
    sub di, di
.bonus:
    push bx
    push si
    push word 3                     ; while it is worn
    shl di, 1
    sub ah, ah
    mov al, [cs:bx + di + t.list]
    mov cx, ax
    push ax
    mov al, [cs:bx + di + t.list + 1]
    push ax
    shr di, 1
    push word 0
    sub cx, 4                       ; Strength, Intelligence, Constitution, Dexterity:
    cmp cx, 4                       ; 8 says "from an item", without it the bonus is announced but lost
    sbb cx, cx
    and cx, 8
    push cx
    push word 0
farcall add_call, ADD
    pop bx
    inc di
    mov ax, di
    cmp al, [cs:bx + t.count]
    jb .bonus
    push bx
    push si
    mov si, [cs:bx + t.name]
    push ss
    pop es
    lea di, [bp - 40]
    cld
.letter:
    cs lodsb
    stosb
    or al, al
    jnz .letter
    lea ax, [bp - 40]
    push ax
farcall name_call, NAME
    pop si
    pop bx
    mov di, [si]
    mov [di + 6], ax
    mov al, [cs:bx + t.type]        ; the game makes a plain one of some kinds: the look follows this
    mov [di + 1], al
    and byte [di + 9], 0xf9
    or byte [di + 9], 3             ; known and enchanted
    mov ax, [cs:bx + t.price]
    add [di + 2], ax
    adc word [di + 4], 0
    mov al, [di]
    sub al, 6
    cmp al, 1
    ja .plain
    or byte [di + 0x0b], 0xf8       ; Diablo Loot shows it like a legendary weapon or armor
.plain:
    mov ax, si
.out:
    pop es
    pop di
    pop si
    mov sp, bp
    pop bp
    ret

random:                             ; ax = n -> 0..n-1
    push bx
    push cx
    push dx
    push es
    push ax
farcall rand_call, RAND
    pop es
    pop dx
    pop cx
    pop bx
    ret

plain:                              ; is al plain floor, 1 or 2? the game puts things nowhere else
    dec al
    and al, 0xfe
    ret

place:                              ; cs:bx = the treasure: on a free square of a room
    mov bp, 12000
.again:
    dec bp
    jz .out
    mov ax, [ROWS]
    call random
    mov cx, ax
    mov ax, [COLUMNS]
    call random
    mov dx, ax
    mov si, cx
    shl si, 6
    add si, dx
    mov ax, si
    shl si, 1
    add si, ax
    add si, MAP
    cmp byte [si + 2], 0
    jne .again
    test byte [si + 1], 1
    jnz .again
    mov al, [si]
    call plain
    jne .again
    cmp bp, 8000
    jb .anywhere
    mov al, [si - 3]                ; open on all four sides: in a room, not a corridor
    call plain
    jne .again
    mov al, [si + 3]
    call plain
    jne .again
    mov al, [si - 192]
    call plain
    jne .again
    mov al, [si + 192]
    call plain
    jne .again
.anywhere:
    push bx
    push cx
    push dx
    push si
farcall walk_call, WALKABLE
    pop dx
    pop cx
    pop bx
    or ax, ax
    jz .again
    push cx
    push dx
    call make
    pop dx
    pop cx
    or ax, ax
    jz .out
    push ax                         ; the floor takes it, or throws it away
    push cx
    push dx
farcall append_call, APPEND
    push ds
    pop es
    sub sp, 80
    mov di, sp
    mov si, s_near
    cld
.letter:
    cs lodsb
    stosb
    or al, al
    jnz .letter
    mov ax, sp
    push ax
    push word 0
farcall print_call, PRINT
    add sp, 80
.out:
    ret

s_near: db "The old songs speak of a treasure lost on this level.", 0
%include TREASURE_DATA
%endif

%ifdef PIECE_BOSS ; ------------------------------------------------ in the segment that makes monsters
dw h_boss
dw ..@boss_call, ..@insert_call, ..@destroy_call
h_boss:                             ; [bp-0xa] = the monster, si = how many random things it gets
    cmp word [bp + 8], 0x10
    jne .out
    push es
    mov di, [bp - 0x0a]
    push si
    mov al, [di + 1]
farcall boss_call, E_BOSS
    pop si
    or ax, ax
    jz .none
    push si
    mov si, ax
    push ax
    push word [di + 8]
    push word -1
    push word 0
farcall insert_call, INSERT
    or ax, ax
    jnz .given
    push si
farcall destroy_call, DESTROY
    pop si
    jmp short .none
.given:
    pop si
    dec si                          ; it takes the place of one of them
.none:
    pop es
    sub dx, dx
.out:
    mov [bp - 8], si
    mov [bp - 6], dx
    mov di, dx
    jmp BOSS_RETURN
%endif
