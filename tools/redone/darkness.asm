; Darkness: below ground the hero sees by torchlight. Everything out of the light lies in deep shadow.
; One byte for every square of the floor: low four bits = the shade drawn now, bits 4-5 = the shade wanted,
; bit 6 = open and in torchlight, bit 7 = open, lit and in view.
; Shades: 0 bright, 1 just discovered, 2 deep shadow, 3 the edge of the torchlight.
BITS 16
CPU 286
org ORIGIN

SHADES    equ STATE + 0x76          ; not saved: selector of the shade map, 0 = not yet
AT_FLOOR  equ STATE + 0x78          ; the floor and the place the shades were made for
AT_PLACE  equ STATE + 0x7a
DARK      equ STATE + 0x80          ; 0 = not asked yet, 1 = on, 2 = off
REACH     equ STATE + 0x86          ; how far the torch shows creatures
LAMP      equ STATE + 0x20 + 3 * LAMP_QUEST
FIRST     equ 0x80                  ; room to look at neighbours outside the map
TORCH_AT  equ FIRST + 0x1000 + 0x80 ; the picture of a torch on the wall
PAPER_AT  equ TORCH_AT + 2          ; the device that holds the picture of the light
LIGHT_AT  equ TORCH_AT + 4          ; 0 = no torch, 2 = a torch, 4 = a torch and what the miner taught
SIZE      equ TORCH_AT + 0x20
ROW       equ HP + 0x20
COLUMN    equ HP + 0x21
PAINT     equ 1                     ; paint what changed
TIME      equ 2                     ; time went by: the torch burns and shows new squares
ALL       equ 4                     ; paint everything

%macro farcall 2
    db 0x9a
    dw %2
..@%1: dw 0xffff
%endmacro
%macro wincall 1
    db 0x9a
..@%1: dw 0xffff, 0
%endmacro

%ifdef PIECE_CORE ; ------------------------------------------------ in the drawing segment
dw h_square, h_row, e_relight, e_switch
dw ..@redraw, ..@onscreen, ..@sight, ..@creature, ..@burn
dw ..@w_alloc, ..@w_lock, ..@w_load, ..@w_icon, ..@w_picture, ..@w_device, ..@w_select, ..@w_text, ..@w_back, ..@w_blit, ..@w_read, ..@w_write, ..@w_scale

; for no torch, a torch and a torch with the miner's skill
ranges:  dw 3, 5, 6                 ; the picture of the light reaches this many squares
bright:  dw 0, 1, 2                 ; so many squares around the hero are fully bright
reveal:  dw 0, 20, 30               ; squares of this distance (squared) are discovered
reaches: dw 0, 4, 5
places:  dw 0, 7 * 32, 18 * 32      ; where it begins in the picture
DEEP_X   equ 31 * 32
heading: db "Darkness", 0
entry:   db "On", 0
ini:     db "CASTLE.INI", 0
yes:     db "1", 0
no:      db "0", 0

; ---- the end of drawing one square; bp is one below the frame
h_square:
    test byte [bp + 0x0b], 3         ; the ground under something, or a square never seen
    jnz .no
    pusha
    push es
    mov si, [bp + 0x0f]
    mov cx, [bp + 0x0d]
    mov dx, [bp + 9]
    mov bx, [bp + 7]
    call shade
    pop es
    popa
.no:
    dec bp
    mov sp, bp
    jmp SQUARE_RETURN

; ---- the end of painting a row: plain ground was painted in one piece
h_row:
    pusha
    push es
    mov di, [bp + 0x0b]
.next:
    cmp di, [bp + 9]
    jge .done
    mov ax, [bp + 0x0d]
    mov bx, ax
    sub bx, [TOP]
    shl bx, 5
    shl ax, 6
    add ax, di
    mov si, ax
    shl si, 1
    add si, ax
    add si, MAP
    cmp byte [si], 0x10
    jae .drawn
    cmp byte [si + 2], 0
    jne .drawn
    mov dx, di
    sub dx, [LEFT]
    shl dx, 5
    mov cx, [bp + 0x0f]
    push di
    call shade
    pop di
.drawn:
    inc di
    jmp .next
.done:
    pop es
    popa
    dec bp
    mov sp, bp
    jmp ROW_RETURN

; ---- si = square, cx = device, dx, bx = place in the window
shade:
    test byte [si + 1], 2
    jz .out
    cmp byte [DARK], 2
    jne .on
.out:
    ret
.on:
    push bp
    mov bp, sp
    sub sp, 16
    mov [bp - 2], cx                 ; device
    mov [bp - 4], dx                 ; place in the window
    mov [bp - 6], bx
    push cx                          ; the small map of the whole floor stays readable: no shadows there
wincall w_scale
    dec ax
    jz .full_size
    jmp .leave
.full_size:
    mov ax, [FLOOR]
    inc ax
    cmp ax, [AT_FLOOR]
    mov ax, 0
    jne .stale                       ; another floor: everything is painted anyway
    mov ax, [ROW]
    cmp ax, [AT_PLACE]
    je .fresh
    mov ax, PAINT
.stale:
    pusha
    call relight
    popa
.fresh:
    mov ax, [SHADES]
    or ax, ax
    jz .leave
    mov es, ax
    mov ax, si
    sub ax, MAP
    sub dx, dx
    mov di, 3
    div di
    mov di, ax                       ; row * 64 + column
    call wall_torch
    mov al, [es:di + FIRST]
    and al, 0x0f
    cmp al, 2
    jb .leave
    push ax
    call creature
    pop ax
    jc .leave
    mov word [bp - 8], DEEP_X        ; place in the picture of the light
    mov word [bp - 10], 0
    cmp al, 3
    je .edge
    mov bl, [si]
    sub bh, bh
    shl bx, 2
    test byte [cs:bx + TILES], 0x40
    jz .draw
    mov word [bp - 10], 32           ; walls are darker still
    jmp .draw
.edge:
    call offset                      ; ax = rows, dx = columns from the hero
    mov bx, [es:LIGHT_AT]
    mov cx, [cs:bx + ranges]
    add ax, cx
    js .leave
    add dx, cx
    js .leave
    shl cx, 1
    cmp ax, cx
    ja .leave
    cmp dx, cx
    ja .leave
    shl ax, 5
    mov [bp - 10], ax
    shl dx, 5
    add dx, [cs:bx + places]
    mov [bp - 8], dx
.draw:
    push es
    sub ax, ax
    sub dx, dx
    call text_color
    mov [bp - 12], ax
    mov [bp - 14], dx
    mov ax, 0xffff
    mov dx, 0x00ff
    call back_color
    pop es
    push ax
    push dx
    push word [bp - 2]
    push word [bp - 4]
    push word [bp - 6]
    push word 32
    push word 32
    push word [es:PAPER_AT]
    push word [bp - 8]
    push word [bp - 10]
    push word 0x0088                 ; what is there and the light
    push word 0x00c6
wincall w_blit
    pop dx
    pop ax
    call back_color
    mov ax, [bp - 12]
    mov dx, [bp - 14]
    call text_color
.leave:
    mov sp, bp
    pop bp
    ret

text_color:                          ; dx:ax = new -> the old one
    push word [bp - 2]
    push dx
    push ax
wincall w_text
    ret
back_color:
    push word [bp - 2]
    push dx
    push ax
wincall w_back
    ret

; ---- di = row * 64 + column -> ax, dx = rows and columns from the hero
offset:
    push cx
    mov ax, di
    shr ax, 6
    mov cl, [ROW]
    sub ch, ch
    sub ax, cx
    mov dx, di
    and dx, 0x3f
    mov cl, [COLUMN]
    sub dx, cx
    pop cx
    ret

; ---- si = square, di = row * 64 + column, frame of shade: a torch on the wall above a lit room
wall_torch:
    call open_air
    jc .no
    mov ax, di
    and ax, 3
    cmp ax, 1
    jne .no
    mov al, [si]
    cmp al, 9
    je .wall
    cmp al, 0x0c
    je .wall
    or al, al
    jne .no
.wall:
    cmp di, 0xfc0
    jae .no
    mov ax, [si + 0xc0]              ; the square below
    and ah, 6
    cmp ah, 6                        ; lit and seen
    jne .no
    mov bl, al
    sub bh, bh
    shl bx, 2
    test byte [cs:bx + TILES], 0x40
    jnz .no
    push es
    push di
    push word [bp - 2]
    push word [bp - 4]
    push word [bp - 6]
    push word [es:TORCH_AT]
wincall w_icon
    pop di
    pop es
.no:
    ret

; ---- si = square, di = row * 64 + column -> carry when a creature is seen there
creature:
    pusha
    push es
    mov bl, [si + 2]
    sub bh, bh
    or bx, bx
    jz .no
    shl bx, 1
    mov bx, [OBJECTS + bx]
    mov bx, [bx]
    mov bx, [bx]
    or bx, bx
    jz .no
    push word [bx]
    mov ax, di
    shr ax, 6
    push ax
    and di, 0x3f
    push di
    push word 1
farcall creature, CREATURE_SEEN
    or ax, ax
    jz .no
    pop es
    popa
    stc
    ret
.no:
    pop es
    popa
    clc
    ret

; ---- after a command
e_relight:
    pusha
    push es
    mov ax, TIME
    mov bx, [FLOOR]
    inc bx
    cmp bx, [AT_FLOOR]
    jne .new
    or al, PAINT
.new:
    call relight
    pop es
    popa
    retf

; ---- the hero's player turns the darkness on or off -> ax = 1 or 2; argument: 1 = a game is on
e_switch:
    push bp
    mov bp, sp
    push es
    push si
    push di
    mov si, yes
    mov al, 1
    cmp byte [DARK], 2
    je .set
    mov si, no
    inc ax
.set:
    mov [DARK], al
    push cs
    push word heading
    push cs
    push word entry
    push cs
    push si
    push cs
    push word ini
wincall w_write
    cmp word [bp + 6], 0
    je .done
    mov ax, PAINT + ALL
    call relight
.done:
    mov al, [DARK]
    sub ah, ah
    pop di
    pop si
    pop es
    pop bp
    retf 2

; ---- ax = PAINT, TIME, ALL
relight:
    push bp
    mov bp, sp
    sub sp, 14
    mov [bp - 2], ax
    mov ax, [FLOOR]
    inc ax
    cmp ax, [AT_FLOOR]
    mov [AT_FLOOR], ax
    mov ax, 1
    jne .floor
    dec ax
.floor:
    mov [bp - 12], ax                ; 1 = the first look at this floor
    mov ax, [ROW]
    cmp ax, [AT_PLACE]
    mov [AT_PLACE], ax
    mov ax, 1
    jne .moved
    dec ax
.moved:
    mov [bp - 4], ax                 ; 1 = the light has moved
    mov ax, [SHADES]
    or ax, ax
    jnz .there
    call begin
    mov ax, [SHADES]
    or ax, ax
    jnz .there
    jmp .leave
.there:
    mov es, ax
    mov byte [REACH], 0
    mov word [bp - 6], 0             ; the shade out of the light
    cmp byte [DARK], 2
    je .light
    call open_air
    jc .light
    mov byte [bp - 6], 0x20
    cmp word [bp - 12], 0
    je .old_floor
    call stairs
.old_floor:
    push es
    mov ax, [bp - 2]
    and ax, TIME
    shr ax, 1
    push ax
farcall burn, E_BURN
    pop es
    or ax, ax
    jz .light
    mov ax, 2
    mov bl, [LAMP]
    and bl, 3
    cmp bl, 3
    jne .light
    mov al, 4
.light:
    cmp ax, [es:LIGHT_AT]
    je .same_light
    mov word [bp - 4], 1
.same_light:
    cmp byte [bp - 6], 0
    jne .dark
    sub ax, ax
.dark:
    mov [es:LIGHT_AT], ax
    mov bx, ax
    mov ax, [cs:bx + reaches]
    mov [REACH], al
    mov ax, [cs:bx + ranges]
    mov [bp - 8], ax
    mov ax, [cs:bx + reveal]
    mov [bp - 10], ax
    mov ax, [cs:bx + bright]
    mov [bp - 14], ax
    ; first the open squares
    mov si, MAP
    sub di, di
.first:
    mov al, [es:di + FIRST]
    and al, 0x0f
    mov [es:di + FIRST], al
    cmp byte [bp - 6], 0
    je .first_next
    mov bl, [si]
    sub bh, bh
    shl bx, 2
    test byte [cs:bx + TILES], 0x40
    jnz .hidden                      ; walls and doors wait for the second round
    call in_range                    ; -> bl = 3 or 0, carry when too far
    jnc .look
    test byte [si + 1], 4
    jz .hidden
.look:
    push bx
    call sight
    pop bx
    or ax, ax
    jz .hidden
    test byte [si + 1], 4
    jnz .lit
    or byte [es:di + FIRST], 0x40
    call discover
    shl bl, 4
    or [es:di + FIRST], bl
    jmp .first_next
.lit:
    or byte [es:di + FIRST], 0x80
    test byte [si + 1], 8            ; a whole room is discovered when the hero comes in
    jnz .first_next
    sub cx, cx
    call discover
    jmp .first_next
.hidden:
    or byte [es:di + FIRST], 0x20
.first_next:
    add si, 3
    inc di
    cmp di, 0x1000
    jb .first
    cmp byte [bp - 6], 0
    je .paint
    ; a wall is seen when an open square beside it is
    mov si, MAP
    sub di, di
.second:
    mov bl, [si]
    sub bh, bh
    shl bx, 2
    test byte [cs:bx + TILES], 0x40
    jz .second_next
    lea bx, [di + FIRST]
    mov al, [es:bx - 65]
    or al, [es:bx - 64]
    or al, [es:bx - 63]
    or al, [es:bx - 1]
    or al, [es:bx + 1]
    or al, [es:bx + 63]
    or al, [es:bx + 64]
    or al, [es:bx + 65]
    test al, 0xc0
    jz .second_next
    test al, 0x80
    jnz .wall_lit
    call in_range
    jc .second_next
    call discover
    and byte [es:di + FIRST], 0x0f
    shl bl, 4
    or [es:di + FIRST], bl
    jmp short .second_next
.wall_lit:
    and byte [es:di + FIRST], 0x0f
    sub cx, cx
    call discover
.second_next:
    add si, 3
    inc di
    cmp di, 0x1000
    jb .second
    ; now paint the squares that changed
.paint:
    mov si, MAP
    sub di, di
.third:
    mov al, [es:di + FIRST]
    mov ah, al
    shr ah, 4
    and ah, 3                        ; wanted
    and al, 0x0f
    test byte [si + 1], 2
    jnz .seen
    sub ah, ah
    mov al, ah
.seen:
    mov [es:di + FIRST], ah
    test byte [bp - 2], PAINT
    jz .third_next
    test byte [bp - 2], ALL
    jnz .show
    cmp ah, al
    jne .show
    cmp ah, 3
    jne .third_next
    cmp word [bp - 4], 0
    je .third_next
.show:
    test byte [si + 1], 2
    jz .third_next
    mov cx, di
    shr cx, 6
    mov dx, di
    and dx, 0x3f
    cmp cl, [ROW]
    jne .elsewhere
    cmp dl, [COLUMN]
    je .third_next
.elsewhere:
    push es
    push di
    push si
    push cx
    push dx
    push cx
    push dx
farcall onscreen, ONSCREEN
    pop dx
    pop cx
    or ax, ax
    jz .off
    push cx
    push dx
    push word 0
farcall redraw, REDRAW
.off:
    pop si
    pop di
    pop es
.third_next:
    add si, 3
    inc di
    cmp di, 0x1000
    jb .third
.leave:
    mov sp, bp
    pop bp
    ret

; ---- di = place, frame of relight -> bl = 0 bright or 3, cx = distance squared; carry when out of the light
in_range:
    call offset
    or ax, ax
    jns .down
    neg ax
.down:
    or dx, dx
    jns .right
    neg dx
.right:
    mov cx, ax
    cmp cx, dx
    jae .far
    mov cx, dx
.far:
    cmp [bp - 8], cx                 ; carry when it is smaller
    jc .out
    mov bl, 0
    cmp cx, [bp - 14]
    jbe .bright
    mov bl, 3
.bright:
    push dx
    mul al
    mov cx, ax
    pop ax
    mul al
    add cx, ax
    clc
.out:
    ret

; ---- cx = distance squared: the hero sees this square for the first time
discover:
    test byte [si + 1], 2
    jnz .no
    test byte [bp - 2], TIME
    jz .no
    cmp byte [bp - 10], 0
    je .no
    cmp cx, [bp - 10]
    ja .no
    or byte [si + 1], 2
    or byte [es:di + FIRST], 1       ; no shade that is ever wanted: it will be painted
.no:
    ret

; ---- di = place -> ax = 1 when the hero can see so far
sight:
    push es
    push cx
    mov al, [ROW]
    sub ah, ah
    push ax
    mov al, [COLUMN]
    push ax
    mov ax, di
    shr ax, 6
    push ax
    mov ax, di
    and ax, 0x3f
    push ax
farcall sight, SIGHT
    pop cx
    pop es
    ret

; ---- somebody keeps a light by every staircase: the room around it is lit for two squares
stairs:
    mov si, MAP
    sub di, di
.next:
    mov al, [si]
    cmp al, 0x11
    je .found
    cmp al, 0x12
    je .found
.more:
    add si, 3
    inc di
    cmp di, 0x1000
    jb .next
    ret
.found:
    push si
    push di
    mov ax, di
    shr ax, 6
    mov cx, ax                       ; row and column
    mov dx, di
    and dx, 0x3f
    mov ax, -2
.rows:
    mov bx, -2
.columns:
    push ax
    push bx
    add ax, cx
    add bx, dx
    cmp ax, 63
    ja .skip
    cmp bx, 63
    ja .skip
    shl ax, 6
    add ax, bx
    mov si, ax
    shl si, 1
    add si, ax
    add si, MAP
    test byte [si + 1], 0x20         ; only inside a room
    jz .skip
    mov bl, [si]
    sub bh, bh
    shl bx, 2
    test byte [cs:bx + TILES], 0x40
    jnz .skip
    or byte [si + 1], 4
.skip:
    pop bx
    pop ax
    inc bx
    cmp bx, 2
    jle .columns
    inc ax
    cmp ax, 2
    jle .rows
    pop di
    pop si
    jmp .more

; ---- the first time: the map of shades, the pictures and the choice of the player
begin:
    push es
    cmp byte [DARK], 0
    jne .asked
    push cs
    push word heading
    push cs
    push word entry
    push word 1
    push cs
    push word ini
wincall w_read
    or ax, ax
    mov al, 1
    jnz .chosen
    inc ax
.chosen:
    mov [DARK], al
.asked:
    push word 0x42
    push word 0
    push word SIZE
wincall w_alloc
    or ax, ax
    jz .leave
    push ax
wincall w_lock
    or dx, dx
    jz .leave
    push dx
    push word [INSTANCE]
    push word 0
    push word ICONS
wincall w_load
    pop es
    mov [es:TORCH_AT], ax
    push es
    push word 0
wincall w_device
    pop es
    mov [es:PAPER_AT], ax
    push es
    push ax
    push word [INSTANCE]
    push word 0
    push word PICTURE
wincall w_picture
    push ax
wincall w_select
    pop es
    mov [SHADES], es
.leave:
    pop es
    ret

; ---- carry when this floor lies under the open sky
open_air:
    mov ax, [FLOOR]
    cmp ax, 2
    jbe .yes
%if PART = 1
    cmp ax, 7
    jb .no
    cmp ax, 9
    jbe .yes
    cmp ax, 21
    je .yes
%endif
.no:
    clc
    ret
.yes:
    stc
    ret
    db "Darkness 1", 0
%endif

%ifdef PIECE_COMMAND ; --------------------------------------------- the end of a command
dw done
dw ..@core_relight
done:
    cmp byte [PLAYING], 1
    jne .no
farcall core_relight, E_RELIGHT
.no:
    pop si
    pop di
    dec bp
    jmp COMMAND_RETURN
%endif

%ifdef PIECE_SIGHT ; ----------------------------------------------- creatures the hero can see: al = what the creature shows, distance [bp-4]
dw seen
seen:
    sub ah, ah
    cmp al, [REACH]
    jae .own
    mov al, [REACH]
.own:
    cmp ax, [bp - 4]
    jmp SEEN_RETURN
%endif

%ifdef PIECE_FLOORS ; ---------------------------------------------- new floors
dw chance, special, story
chance:                             ; ax = chance in a hundred that a room is lit: half as many
    cmp byte [DARK], 2
    je .no
    shr ax, 1
.no:
    mov [bp - 8], ax
    jmp CHANCE_RETURN
special:                            ; the special rooms are always lit
    cmp byte [DARK], 2
    je .no
    jmp SPECIAL_LIT
.no:
    cmp ax, [bp - 8]
    jmp SPECIAL_RETURN
story:                              ; and so is every room that belongs to a floor (the game leaves one dark)
    cmp byte [DARK], 2
    je .game
    jmp STORY_LIT
.game:
    cmp word [cs:di], 0x17
    jmp STORY_RETURN
%endif

%ifdef PIECE_MENU ; ------------------------------------------------ the menu: si = command
dw menu
dw ..@core_switch, ..@say
menu:
    cmp si, MENU_DARK
    je .dark
    cmp si, MENU_TORCH
    jne .no
    cmp byte [PLAYING], 1
    jne .no
    mov ax, 0x5e
    jmp MENU_COMMAND
.no:
    jmp NEXT_MENU
.dark:
    mov al, [PLAYING]
    cmp al, 1
    je .play
    sub al, al
.play:
    sub ah, ah
    push ax
farcall core_switch, E_SWITCH
    cmp byte [PLAYING], 1
    jne .no
    add ax, TEXT_ON - 1
    push ax
    push word 1
farcall say, MESSAGE
    jmp .no
%endif
