; Time & Weather: outside, the light follows the clock, and now and then light rain or snow falls. Under a roof or below
; ground nothing is touched. Every square under the open sky is drawn into a small picture first, gets its colors of the
; hour there, and only then goes to the screen: whole colors change, nothing is dithered, nothing flickers.
BITS 16
CPU 286
org ORIGIN

SOUND_SKY  equ STATE + 0x8c         ; what Enhanced Audio plays: 0 dry, 1 rain, 2 snow
SOUND_TIME equ STATE + 0x8d         ; 0 day, 1 dawn, 2 night
PHASE      equ STATE + 0x8e         ; 0 day, 1 dawn, 2 dusk, 3 evening, 4 night
SKY        equ STATE + 0x8f         ; 0 clear, 1 rain, 2 snow
BLOCK      equ STATE + 0x90         ; our memory
CANVAS     equ STATE + 0x92         ; the small picture: device, bitmap, what the device held before
BITMAP     equ STATE + 0x94
BEFORE     equ STATE + 0x96
FRAME      equ STATE + 0x98         ; rain and snow move on with every step
ON         equ STATE + 0x99         ; 0 = not asked yet, 1 = on, 2 = off
AT_FLOOR   equ STATE + 0x9a         ; the floor this was worked out for, 0 = none
AT_TIME    equ STATE + 0x9c
REAL       equ STATE + 0x9e         ; the device a square is really meant for, 0 = drawn as ever
COLORS_OF  equ STATE + 0xa0         ; the palette
SALT       equ STATE + 0xa2         ; other weather every time the game is started
SIMPLE     equ STATE + 0xa4         ; 1 = the screen has sixteen colors
RAW        equ STATE + 0xaa         ; 1 = the screen has 256 colors: we work on its own numbers, which is far quicker
TUNE       equ STATE + 0xac         ; 1 = look up our colors on the screen again, 0x100 = the first time is over
FLIP       equ STATE + 0xae         ; its pictures begin with the upper line
SCREEN     equ STATE + 0xb0
ROW        equ HP + 0x20             ; of the hero
LAST       equ STATE + 0xa6         ; a square of a radius
EDGE       equ STATE + 0xa9         ; 1 = a square past the edge of the map: no lamps, rain or snow
BUSY       equ STATE + 0xa8         ; 1 = we repaint, so the hero has to be drawn again

HEAD4 equ 0                         ; in our memory: header, what the colors of the screen are called there, header, bits
NAMES equ 0x70
NAMED equ 0x80
HEAD8 equ 0x90
BITS4 equ 0x1c0
BITS8 equ 0x3c0
READ  equ 0x7c0                     ; with 256 colors: what each number on the screen stands for, and back
WRITE equ 0x8c0
TRY   equ 0x900
SAMPLE equ TRY + 30 * 32           ; the lowest two lines
ROOM  equ 0xd00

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
dw h_draw, h_square, h_row, e_update, e_switch, h_edge
dw ..@onscreen, ..@say
dw ..@w_alloc, ..@w_lock, ..@w_ticks, ..@w_device, ..@w_getdc, ..@w_release, ..@w_bitmap, ..@w_caps, ..@w_palette, ..@w_select, ..@w_origin
dw ..@w_get, ..@w_set, ..@w_use, ..@w_realize, ..@w_read, ..@w_write
dw ..@w_bits, ..@w_store, ..@w_blit, ..@w_sample, ..@w_waiting, ..@w_visible, ..@w_mode, ..@w_fill, ..@w_again

heading: db "TimeWeather", 0
entry:   db "On", 0
ini:     db "CASTLE.INI", 0
yes:     db "1", 0
no:      db "0", 0
hours:   db 64, 0, 76, 2, 88, 3, 132, 4, 144, 1     ; up to this part of the day: light
%include "weather.tmp.inc"          ; palette, tables, simple, drops, lamps

; ---- the start of drawing one square: [bp + 0xe] square, 0xc device, 0xa kind, 8 and 6 place in the window
h_draw:
    sub sp, 0x24
    test byte [bp + 0x0a], 3         ; the ground under something is drawn into a small picture already
    jnz .plain
    call active
    jnc .plain
    pusha
    push es
    mov ax, [bp + 0x0c]
    mov [REAL], ax
    push word [CANVAS]
    push word [BITMAP]
    call select
    mov [BEFORE], ax
    push word [CANVAS]
    mov ax, [bp + 8]
    neg ax
    push ax
    mov ax, [bp + 6]
    neg ax
    push ax
    call origin
    mov ax, [CANVAS]
    mov [bp + 0x0c], ax
    mov bx, [bp + 0x0e]
    mov bl, [bx]
    sub bl, FIRST_HOUSE
    cmp bl, LAST_HOUSE - FIRST_HOUSE
    ja .ready
    sub bh, bh
    shl bx, 1
    mov word [bx + PAINTED], 0       ; every square gets its own part of a building
.ready:
    pop es
    popa
.plain:
    jmp DRAW_RETURN

; ---- the end of drawing one square; bp is one below the frame
h_square:
    test byte [bp + 0x0b], 3
    jnz .no
    pusha
    push es
    mov di, [bp + 0x0d]
    cmp word [REAL], 0
    je .plain
    call finish
    mov di, [REAL]
    mov word [REAL], 0
.plain:
    cmp byte [BUSY], 0
    je .drawn
    mov ax, [ROW]                    ; al = row, ah = column
    mov dl, ah
    sub ah, ah
    sub dh, dh
    shl ax, 6
    add ax, dx
    mov dx, ax
    shl ax, 1
    add ax, dx
    add ax, MAP
    cmp ax, [bp + 0x0f]
    jne .drawn
    push di
    push word 0
    push cs
    call HERO
.drawn:
    pop es
    popa
.no:
%if SQUARE_CHAIN
    jmp SQUARE_CHAIN
%else
    dec bp
    mov sp, bp
    jmp SQUARE_RETURN
%endif

; ---- the start of painting a row: plain ground is painted in one piece, so take over
h_row:
    sub sp, 0x12
    call active
    jnc .plain
    push si
    push di
    mov di, [bp + 0x0a]
    mov si, [bp + 0x0c]
    cmp si, [TOP]
    jne .tuned
    mov byte [TUNE], 1
.tuned:
    shl si, 6
    add si, di
    mov ax, si
    shl si, 1
    add si, ax
    add si, MAP
.next:
    cmp di, [bp + 8]
    jge .done
    mov ax, di                       ; only what is really missing on the screen
    sub ax, [LEFT]
    shl ax, 5
    mov dx, [bp + 0x0c]
    sub dx, [TOP]
    shl dx, 5
    mov cx, ax
    add cx, 32
    mov bx, dx
    add bx, 32
    push bx                          ; a rectangle: left, top, right, bottom
    push cx
    push dx
    push ax
    mov bx, sp
    push word [bp + 0x0e]
    push ss
    push bx
wincall w_visible
    add sp, 8
    or ax, ax
    jz .skip
    push si
    push word [bp + 0x0e]
    mov ax, [bp + 6]
    neg ax
    sbb ax, ax
    and ax, 4
    push ax
    push cs
    call DRAW_ONE
.skip:
    add si, 3
    inc di
    jmp .next
.done:
    pop di
    pop si
    lea sp, [bp - 2]
    jmp ROW_RETURN
.plain:
    jmp ROW_START

; ---- Graphics Overhaul paints a square past the edge of the map: device, brush, rectangle, x, y -> ax = 1 when it is done
h_edge:
%if EDGE_CHAIN
    call active
    jnc .plain
    push bp
    mov bp, sp
    push bx
    push cx
    push dx
    push es
    push word [bp + 0x0c]
wincall w_mode
    pop es
    pop dx
    pop cx
    pop bx
    cmp ax, 1
    je .ours
    pop bp                           ; the map window keeps its colors
.plain:
    jmp EDGE_CHAIN
.ours:
    pusha
    push es
    mov ax, [bp + 0x0c]
    mov [REAL], ax
    push word [CANVAS]
    push word [BITMAP]
    call select
    mov [BEFORE], ax
    mov si, [bp + 8]
    push word [CANVAS]
    mov ax, [ss:si]
    neg ax
    push ax
    mov ax, [ss:si + 2]
    neg ax
    push ax
    call origin
    push word [CANVAS]
    push word [bp + 0x0a]
    push word [bp + 8]
    push word [bp + 6]
    push word [bp + 4]
    call EDGE_CHAIN
    or ax, ax
    jnz .drawn
    push word [CANVAS]
    push ss
    push word [bp + 8]
    push word [bp + 0x0a]
wincall w_fill
.drawn:
    mov byte [EDGE], 1
    mov si, [bp + 8]
    push bp
    push word [ss:si]
    push word [ss:si + 2]
    mov bp, sp
    sub bp, 7                        ; finish looks for the place in the window at bp + 9 and bp + 7
    call finish
    add sp, 4
    pop bp
    mov byte [EDGE], 0
    mov word [REAL], 0
    pop es
    popa
    pop bp
    mov ax, 1
    ret 10
%else
wincall w_mode
wincall w_fill
%endif

; ---- carry when the light or the sky changes anything here
active:
    push ax
    cmp byte [ON], 2
    je .no
    call open_air
    jnc .no
    call ready
    jc .no
    mov ax, [FLOOR]
    inc ax
    cmp ax, [AT_FLOOR]
    je .known
    call look
.known:
    cmp word [PHASE], 0              ; and the sky
    je .no
    pop ax
    stc
    ret
.no:
    pop ax
    clc
    ret

select:                              ; arguments: device, object -> the one before
    push bp
    mov bp, sp
    push word [bp + 6]
    push word [bp + 4]
wincall w_select
    pop bp
    ret 4

origin:                              ; arguments: device, x, y: where the small picture begins
    push bp
    mov bp, sp
    push word [bp + 8]
    push word [bp + 6]
    push word [bp + 4]
wincall w_origin
    pop bp
    ret 6

; ---- the small picture is drawn: give it its colors and show it
finish:
    push word [CANVAS]
    push word [BEFORE]
    call select
    cmp word [RAW], 0
    jne raw
    mov ax, [BLOCK]
    push word [CANVAS]
    push word [BITMAP]
    push word 0
    push word 32
    push ax
    push word BITS4
    push ax
    push word HEAD4
    push word 0
wincall w_get
    mov es, [BLOCK]
    cmp byte [es:NAMED], 0
    jne .named
    call name_colors
.named:
    push ds
    push es
    pop ds
    mov si, BITS4
    mov di, BITS8
    mov bx, NAMES
    mov cx, 512
    cld
.pair:
    lodsb
    mov ah, al
    shr al, 4
    xlatb
    stosb
    mov al, ah
    and al, 15
    xlatb
    stosb
    loop .pair
    pop ds
    call extras
    push word [REAL]
    push word [COLORS_OF]
    call use
    push ax
    push word [REAL]
    call realize
    mov ax, [REAL]
    mov si, BITS8
    mov di, HEAD8
    call to_device
    pop ax
    push word [REAL]
    push ax
    call use
    ret

; ---- the same with 256 colors
raw:
    mov si, BITS8
    call numbers
    cmp byte [TUNE], 0
    je .tuned
    call tune
.tuned:
    mov es, [BLOCK]
    mov bx, READ
    call translate
    call extras
    mov bx, WRITE
    call translate
    push word [BITMAP]
    push word 0
    push word 1024
    push es
    push word BITS8
wincall w_store
    push word [CANVAS]
    push word [BITMAP]
    call select
    push word [REAL]
    push word [bp + 9]
    push word [bp + 7]
    push word 32
    push word 32
    push word [CANVAS]
    push word [bp + 9]
    push word [bp + 7]
    push word 0x00cc
    push word 0x0020
wincall w_blit
    push word [CANVAS]
    push word [BEFORE]
    call select
    ret

translate:                           ; es = our memory, bx = table
    push ds
    push es
    pop ds
    mov si, BITS8
    mov di, si
    mov cx, 1024
    cld
.next:
    lodsb
    xlatb
    stosb
    loop .next
    pop ds
    ret

numbers:                               ; the small picture to our memory at si
    push word [BITMAP]
    push word 0
    push word 1024
    push word [BLOCK]
    push si
wincall w_bits
    ret

; ---- draw our colors into the small picture and see what numbers they get on this screen
tune:
    mov es, [BLOCK]
    cld
    mov di, TRY
    sub ax, ax
    mov cx, 512
    rep stosw
    mov di, TRY
    mov ah, 32                       ; the picture begins with the lowest line
.pixel:
    mov al, ah
    and al, 63
    stosb
    inc ah
    cmp ah, 96
    jb .pixel
    cmp byte [TUNE + 1], 0
    jne .ours
    mov byte [TUNE + 1], 1           ; the colors of the game, once
    mov byte [es:HEAD4 + 14], 8
    mov byte [es:HEAD4 + 32], 16
    push ds
    push cs
    pop ds
    mov si, simple
    mov di, HEAD4 + 40
    mov cx, 32
    rep movsw
    pop ds
    mov di, HEAD4
    call sample
    mov di, READ
    mov ax, 0x0808
    mov cx, 128
    rep stosw
    sub ax, ax
.read:
    mov si, ax
    mov bl, [es:si + SAMPLE]
    sub bh, bh
    mov [es:bx + READ], al
    inc ax
    cmp al, 16
    jb .read
    jmp tune
.ours:
    push word [REAL]
    push word [COLORS_OF]
    call use
    push ax
    push word [REAL]
    call realize
    push word [CANVAS]
    push word [COLORS_OF]
    call use
    push ax
    push word [CANVAS]
    call realize
    mov di, HEAD8
    call sample
    pop ax
    push word [CANVAS]
    push ax
    call use
    pop ax
    push word [REAL]
    push ax
    call use
    mov es, [BLOCK]
    push ds
    push es
    pop ds
    mov si, SAMPLE
    mov di, WRITE
    mov cx, 32
    cld
    rep movsw
    pop ds
    mov byte [TUNE], 0
    ret
sample:                              ; di = header with the colors -> their numbers on the screen
    push word [CANVAS]
    push word [BITMAP]
    push word 0
    push word 32
    push word [BLOCK]
    push word TRY
    push word [BLOCK]
    push di
    push word 0
wincall w_sample
    mov si, TRY
    call numbers
    mov es, [BLOCK]
    cld
    ret

realize:                             ; argument: device
    push bp
    mov bp, sp
    push word [bp + 4]
wincall w_realize
    pop bp
    ret 2

to_device:                           ; ax = device, si = picture, di = header, in our memory; to the place of the square
    push ax
    push word [bp + 9]
    push word [bp + 7]
    push word 32
    push word 32
    push word 0
    push word 0
    push word 0
    push word 32
    push word [BLOCK]
    push si
    push word [BLOCK]
    push di
    push word 0
wincall w_set
    ret

; ---- lamps, rain and snow
extras:
    cmp byte [EDGE], 0
    je .inside
    ret
.inside:
    mov si, [bp + 0x0f]
    mov ax, si
    sub ax, MAP
    sub dx, dx
    mov cx, 3
    div cx
    mov di, ax                       ; row * 64 + column
    cmp byte [PHASE], 3
    jb .sky
    push di
    call lamp
    pop di
.sky:
    mov bl, [SKY]
    sub bh, bh
    dec bx
    js .done
    mov ax, di
    shr ax, 6
    mov dx, ax
    shl ax, 3
    sub ax, dx
    mov dx, di
    and dx, 0x3f
    add ax, dx
    shl dx, 1
    add ax, dx
    add al, [FRAME]                  ; 7 rows + 3 columns + time
    and ax, 7
    shl bx, 3
    add bx, ax
    shl bx, 1
    mov si, [cs:bx + drops]
    mov al, RAIN
    cmp bx, 16
    jb .drop
    mov al, SNOW
.drop:
    mov di, [cs:si]
    inc si
    inc si
    cmp di, -1
    je .done
    xor di, [FLIP]
    mov [es:di + BITS8], al
    jmp .drop
.done:
    ret

use:                                 ; arguments: device, palette -> the one before
    push bp
    mov bp, sp
    push word [bp + 6]
    push word [bp + 4]
    push word 0
wincall w_use
    pop bp
    ret 4

; ---- es = our memory: which of the sixteen colors each number stands for on this screen
name_colors:
    mov byte [es:NAMED], 1
    sub si, si
.next:
    mov di, si
    shl di, 2
    sub cx, cx                       ; cl = full colors, ch = half colors
    sub dx, dx                       ; dl = 1: light grey
    mov bx, 2                        ; blue, green, red
.channel:
    push bx
    neg bx
    add bx, 2
    mov al, [es:HEAD4 + 40 + di + bx]
    pop bx
    shl cl, 1
    shl ch, 1
    cmp al, 64
    jb .dark
    or ch, 1
    cmp al, 161
    jb .dark
    mov dl, 1
    cmp al, 224
    jb .dark
    or cl, 1
.dark:
    dec bx
    jns .channel
    mov al, cl
    or al, al
    jz .dim
    add al, 8
    jmp short .set
.dim:
    mov al, 7
    or dl, dl
    jnz .set
    mov al, ch
    cmp al, 7
    jne .set
    inc al
.set:
    mov [es:NAMES + si], al
    inc si
    cmp si, 16
    jb .next
    ret

; ---- si = square, di = row * 64 + column, es = our memory: the lights of a building after dark
lamp:
    push bp
    mov al, [si]
    mov ah, al
    sub ah, FIRST_HOUSE
    cmp ah, LAST_HOUSE - FIRST_HOUSE
    ja .no
    sub cx, cx                       ; ch = row, cl = column in the building
.up:
    cmp di, 64
    jb .top
    cmp al, [si - 0xc0]
    jne .top
    sub si, 0xc0
    sub di, 64
    inc ch
    jmp .up
.top:
    and di, 0x3f
.left:
    or di, di
    jz .found
    cmp al, [si - 3]
    jne .found
    sub si, 3
    dec di
    inc cl
    jmp .left
.found:
    mov ah, al
    mov al, [FLOOR]
    mov bx, lamps
.search:
    mov dx, [cs:bx]
    cmp dl, 0xff
    je .no
    cmp ax, dx
    je .this
    mov dl, [cs:bx + 2]
    sub dh, dh
    shl dx, 3
    add bx, dx
    add bx, 3
    jmp .search
.no:
    pop bp
    ret
.this:
    mov al, ch
    sub ah, ah
    shl ax, 5
    mov dx, ax                       ; dx, bp = where this square begins in the building
    mov al, cl
    sub ah, ah
    shl ax, 5
    mov bp, ax
    mov cl, [cs:bx + 2]
    sub ch, ch
    add bx, 3
.shape:
    pusha
    mov si, bx
    mov di, [cs:si]                  ; left, top, width, kind and height
    sub di, bp
    mov bx, [cs:si + 2]
    sub bx, dx
    mov cx, [cs:si + 4]
    mov dx, [cs:si + 6]
    or dh, dh
    jz .window
    cmp dh, 1
    je .door
    ; a fire: four pixels
    mov al, WINDOW
    call put
    inc di
    mov al, FLAME
    call put
    inc bx
    mov al, WINDOW
    call put
    dec di
    mov al, FLAME
    call put
    jmp .next
.window:                             ; cl = width, dl = height; a faint frame of light around it
    sub si, si
.wy:
    push cx
    push di
    sub ch, ch
.wx:
    mov al, HALF
    cmp ch, 2
    jb .glow
    mov ah, ch
    sub ah, 2
    cmp ah, cl
    jae .glow
    mov ax, si
    sub al, 2
    jb .faint
    cmp al, dl
    jae .faint
    mov al, WINDOW
    jmp short .glow
.faint:
    mov al, HALF
.glow:
    call put
    inc di
    inc ch
    mov ah, cl
    add ah, 4
    cmp ch, ah
    jb .wx
    pop di
    pop cx
    inc bx
    inc si
    mov ax, dx
    sub ah, ah
    add ax, 4
    cmp si, ax
    jb .wy
    jmp .next
.door:                               ; cx = radius
    mov bp, cx
    mov si, cx
    neg si                           ; down
.dy:
    mov cx, bp
    neg cx                           ; across
.dx:
    push dx
    mov ax, si
    imul si
    mov dx, ax
    push dx
    mov ax, bp
    imul bp
    mov [LAST], ax
    mov ax, cx
    imul cx
    pop dx
    add ax, dx
    mov dx, [LAST]
    cmp ax, dx
    ja .outside
    shl ax, 3
    imul dx, dx, 3
    cmp ax, dx
    mov al, LIT
    jbe .strong
    mov al, HALF
.strong:
    push di
    push bx
    add di, cx
    add bx, si
    call put
    pop bx
    pop di
.outside:
    pop dx
    inc cx
    cmp cx, bp
    jle .dx
    inc si
    cmp si, bp
    jle .dy
.next:
    popa
    add bx, 8
    loop .again
    pop bp
    ret
.again:
    jmp .shape

put:                                 ; di = x, bx = y, al = light or color
    cmp di, 32
    jae .no
    cmp bx, 32
    jae .no
    push bx
    neg bx
    add bx, 31
    shl bx, 5
    add bx, di
    xor bx, [FLIP]
    cmp al, WINDOW
    jae .color
    cmp byte [es:BITS8 + bx], 16
    jae .out
    add [es:BITS8 + bx], al
    jmp short .out
.color:
    mov [es:BITS8 + bx], al
.out:
    pop bx
.no:
    ret

; ---- after a command
e_update:
    pusha
    push es
    cmp byte [ON], 2
    je .none
    call open_air
    jnc .none
    call ready
    jc .none
    mov ax, [FLOOR]
    inc ax
    cmp ax, [AT_FLOOR]
    je .same
    call look
    jmp .leave
.none:
    mov word [SOUND_SKY], 0
    mov word [AT_FLOOR], 0
    jmp .leave
.same:
    push word [PHASE]
    call look
    pop ax
    cmp ax, [PHASE]
    je .steady
    cmp ah, [SKY]
    mov al, [SKY]
    mov dx, TEXT_SKY
    jne .tell
    mov al, [PHASE]
    mov dx, TEXT_TIME
.tell:
    sub ah, ah
    add ax, dx
    push ax
    push word 1
farcall say, MESSAGE
    mov al, 1
    call repaint
    jmp .leave
.steady:
    cmp byte [SKY], 0
    je .leave
    mov ax, [CLOCK]
    cmp ax, [AT_TIME]
    je .leave
    mov [AT_TIME], ax
    inc byte [FRAME]
wincall w_waiting
    or ax, ax
    jnz .leave                       ; the player is in a hurry
    sub al, al
    call repaint
.leave:
    pop es
    popa
    retf

; ---- the player turns it on or off -> ax = 1 or 2; argument: 1 = a game is on
e_switch:
    push bp
    mov bp, sp
    push es
    push si
    push di
    call ready
    mov si, yes
    mov al, 1
    cmp byte [ON], 2
    je .set
    mov si, no
    inc ax
.set:
    mov [ON], al
    push cs
    push word heading
    push cs
    push word entry
    push cs
    push si
    push cs
    push word ini
wincall w_write
    mov word [AT_FLOOR], 0
    mov word [SOUND_SKY], 0
    cmp word [bp + 6], 0
    je .done
    call open_air
    jnc .done
    cmp byte [ON], 2
    je .paint
    call look
.paint:
    mov al, 1
    call repaint
.done:
    mov al, [ON]
    sub ah, ah
    pop di
    pop si
    pop es
    pop bp
    retf 2

; ---- the light and the sky of this moment
look:
    pusha
    push es
    mov ax, [CLOCK + 2]
    sub dx, dx
    mov bx, 1000
    div bx
    mov ax, [CLOCK]
    div bx                           ; 1000 units are 200 seconds of the game
    mov si, ax
    sub dx, dx
    mov bx, 144                      ; one day is eight hours on the game's clock: about half an hour of play
    div bx
    mov bx, hours
.hour:
    cmp dl, [cs:bx]
    jb .light
    add bx, 2
    jmp .hour
.light:
    mov cl, [cs:bx + 1]
    ; fine weather and the rest take turns, each for as long as it likes
    mov ax, si
    mov al, ah
    sub ah, ah
    imul ax, ax, 0x4e35
    add ax, [SALT]
    mov di, ax                       ; chance
    and si, 0xff
    sub bx, bx                       ; bx = the end of this spell
    sub ch, ch                       ; ch = the sky
.spell:
    call chance
    or ch, ch
    jnz .wet
    and ax, 0x7f
    cmp al, 96
    jb .fine
    sub al, 48
.fine:
    add ax, 24
    jmp short .length
.wet:
    and ax, 0x3f
    cmp al, 48
    jb .short
    sub al, 32
.short:
    add ax, 6
.length:
    add bx, ax
    cmp si, bx
    jb .sky
    call chance
    or ch, ch
    mov ch, 0
    jnz .spell
    inc ch
    cmp al, 154                      ; three in five are rain
    jb .spell
    inc ch
    jmp .spell
.sky:
    mov [PHASE], cx
    mov al, ch
    sub ah, ah
    cmp cl, 1
    jb .quiet
    ja .late
    inc ah
.late:
    cmp cl, 3
    jb .quiet
    mov ah, 2
.quiet:
    mov [SOUND_SKY], ax
    mov ax, [FLOOR]
    inc ax
    mov [AT_FLOOR], ax
    mov es, [BLOCK]                  ; the colors of the hour
    mov al, cl
    sub ah, ah
    imul ax, ax, COLORS * 4
    add ax, tables
    cmp word [SIMPLE], 0
    je .many
    add ax, simple - tables
.many:
    push ds
    mov byte [TUNE], 1
    push cs
    pop ds
    mov si, ax
    mov di, HEAD8 + 40
    mov cx, COLORS * 2
    cld
    rep movsw
    pop ds
    pop es
    popa
    ret
chance:                              ; di -> al = 0 to 255
    imul di, di, 25173
    add di, 13849
    mov ax, di
    mov al, ah
    sub ah, ah
    ret

; ---- al = 1: every square in the window, 0: every eighth
repaint:
    push bp
    mov bp, sp
    sub sp, 2
    mov [bp - 2], ax
    mov byte [BUSY], 1
    or al, al
    jz .some
    push ds                          ; the buildings are painted again, too
    pop es
    mov di, PAINTED
    mov cx, HOUSES
    sub ax, ax
    cld
    rep stosw
.some:
    mov ax, [WINDOW_OF]
    call get_device
    mov [SCREEN], ax
    mov cx, [TOP]
.row:
    mov dx, [LEFT]
.column:
    push cx
    push dx
    push cx
    push dx
farcall onscreen, ONSCREEN
    pop dx
    pop cx
    or ax, ax
    jz .end_of_row
    cmp byte [bp - 2], 0
    jne .paint
    mov al, cl
    shl al, 1
    add al, cl
    add al, dl
    add al, [FRAME]
    test al, 7
    jnz .next
.paint:
    push cx
    push dx
    push cx
    push dx
    call paint
    pop dx
    pop cx
.next:
    inc dx
    cmp dx, 64
    jb .column
.end_of_row:
    cmp dx, [LEFT]
    je .leave                        ; the whole row lies below the window
    inc cx
    cmp cx, 64
    jb .row
.leave:
    mov ax, [WINDOW_OF]
    mov dx, [SCREEN]
    call release
    mov byte [BUSY], 0
    cmp byte [bp - 2], 0
    je .ready
    push word [WINDOW_OF]            ; past the edge of the map, too
    push word 0
    push word 0
    push word 0
wincall w_again
.ready:
    mov sp, bp
    pop bp
    ret

paint:                               ; arguments: row, column; [SCREEN] = device
    push bp
    mov bp, sp
    mov ax, [bp + 6]
    shl ax, 6
    add ax, [bp + 4]
    mov cx, ax
    shl ax, 1
    add ax, cx
    add ax, MAP
    push ax
    push word [SCREEN]
    push word 0
    push cs
    call DRAW_ONE
    pop bp
    ret 4

get_device:                          ; ax = window
    push ax
wincall w_getdc
    ret
release:                             ; ax = window, dx = device
    push ax
    push dx
wincall w_release
    ret

; ---- the first time: our memory and the choice of the player; carry when it is off or there is no memory
ready:
    push ax
    push bx
    push cx
    push dx
    push si
    push di
    push es
    cmp byte [ON], 0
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
    mov [ON], al
.asked:
    cmp word [COLORS_OF], 0
    jne .there
wincall w_ticks
    mov [SALT], ax
    push word 0x42                   ; movable, cleared
    push word 0
    push word ROOM
wincall w_alloc
    or ax, ax
    jz .broken
    push ax
wincall w_lock
    or dx, dx
    jz .broken
    mov [BLOCK], dx
    mov es, dx
    mov bx, HEAD4
    mov cx, 4
.head:
    mov byte [es:bx], 40
    mov byte [es:bx + 4], 32
    mov byte [es:bx + 8], 32
    mov byte [es:bx + 12], 1
    mov [es:bx + 14], cx
    mov bx, HEAD8
    shl cx, 1
    cmp cx, 16
    jb .head
    mov byte [es:HEAD8 + 32], COLORS
    push word 0
wincall w_device
    or ax, ax
    jz .broken
    mov [CANVAS], ax
    sub ax, ax                       ; the screen
    call get_device
    mov si, ax
    push ax
    push word 32
    push word 32
wincall w_bitmap
    mov [BITMAP], ax
    mov ax, 12
    call ability
    mov di, ax
    mov ax, 14
    call ability
    mul di                           ; bits for one pixel
    push ax
    sub ax, ax
    mov dx, si
    call release
    pop ax
    cmp ax, 8
    jne .slow
    inc byte [RAW]
    mov word [FLIP], 0x3e0
.slow:
    cmp ax, 5
    sbb ax, ax
    neg ax
    mov [SIMPLE], ax
    push cs
    push word palette
wincall w_palette
    or ax, ax
    jz .broken
    cmp word [BITMAP], 0
    je .broken
    mov [COLORS_OF], ax
.there:
    cmp byte [ON], 2
    je .none
    clc
    jmp short .leave
.broken:
    mov byte [ON], 2
.none:
    stc
.leave:
    pop es
    pop di
    pop si
    pop dx
    pop cx
    pop bx
    pop ax
    ret

ability:                             ; si = the screen, ax = what
    push si
    push ax
wincall w_caps
    ret

; ---- carry when this floor lies under the open sky
open_air:
    push ax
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
    pop ax
    clc
    ret
.yes:
    pop ax
    stc
    ret
    db "Time & Weather 1", 0
%endif

%ifdef PIECE_COMMAND ; --------------------------------------------- the end of a command
dw done
dw ..@core_update
done:
    cmp byte [PLAYING], 1
    jne .no
farcall core_update, E_UPDATE
.no:
%if COMMAND_CHAIN
    jmp COMMAND_CHAIN
%else
    pop si
    pop di
    dec bp
    jmp COMMAND_RETURN
%endif
%endif

%ifdef PIECE_MENU ; ------------------------------------------------ the menu: si = command
dw menu
dw ..@core_switch, ..@say
menu:
    cmp si, MENU_WEATHER
    jne .no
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
.no:
    jmp NEXT_MENU
%endif
