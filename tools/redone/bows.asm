; Bows and torches: one source, assembled once for every game segment it adds code to (PIECE).
; WITH_BOWS and WITH_TORCHES say which of the two the hero can find; the code always knows both.
BITS 16
CPU 286
org ORIGIN

SHORT_BOW equ 0x15                  ; wand types the game does not use
LAST_BOW  equ 0x17
BUNDLE    equ 0x18
TORCH     equ 0x19
SHOOT     equ 0xc0                  ; an effect number the game does not use
PACK_SLOT equ 0x100                 ; Activate menu: slot numbers from here are places in the pack
FULL_BUNDLE equ 20
ARROW_PRICE equ 6
TORCHES   equ 5                     ; in a new bundle
BURN      equ 30000                 ; how long one torch lasts: about 600 steps
LOW       equ 3000
LONGEST   equ 1500                  ; no single command burns more, so a night's rest costs next to nothing
LIT       equ 0x1a                  ; in the record of a torch: 1 = burning
LEFT      equ 0x1c                  ; how much of the first torch is left
%ifndef STATE                       ; pieces that do not use it
%define STATE 0
%endif
SOUND     equ STATE + 0x88          ; read by Enhanced Audio: see sounds.asm
DARK      equ STATE + 0x80          ; not saved: 2 = darkness is switched off
BURNT     equ STATE + 0x82          ; the time up to which the torch has burnt

%macro farcall 2
    db 0x9a
    dw %2
..@%1: dw 0xffff
%endmacro
%macro enter_far 1
    push ds
    pop ax
    nop
    inc bp
    push bp
    mov bp, sp
    push ds
    mov ds, ax
    sub sp, %1
    push di
    push si
%endmacro
%macro leave_far 1
    pop si
    pop di
    dec bp
    dec bp
    mov sp, bp
    pop ds
    pop bp
    dec bp
    retf %1
%endmacro
; price, most arrows, dice, sides, extra damage
%macro table 0
rows:
    dw 700, 20, 1, 6, 1             ; Short Bow
    dw 3000, 25, 1, 10, 2           ; Long Bow
    dw 9500, 30, 2, 8, 4            ; Elven Bow
    dw 20, FULL_BUNDLE, 0, 0, 0     ; Bundle of Arrows
    dw 0, FULL_BUNDLE, 0, 0, 0      ; Bundle of Torches
; bx = record -> si = its row; keeps everything else
row:
    push ax
    mov al, [bx + 1]
    sub ah, ah
    sub ax, SHORT_BOW
    mov si, ax
    shl si, 2
    add si, ax
    shl si, 1
    add si, rows
    pop ax
    ret
; bx = record: what it is worth with the arrows it holds now
price:
    push si
    push ax
    push dx
    call row
    mov ax, [bx + 0x0e]
    shr ax, 2
    mov dx, ARROW_PRICE
    cmp byte [bx + 1], TORCH
    jne %%arrow
    shl dx, 1
%%arrow:
    mul dx
    add ax, [cs:si]
    adc dx, 0
    mov [bx + 2], ax
    mov [bx + 4], dx
    pop dx
    pop ax
    pop si
    ret
%endmacro

%ifdef PIECE_CORE ; ------------------------------------------------ the spell segment
dw effect, quick, clicked, arrow_flight, torch_key, burn
dw ..@message_a, ..@message_b, ..@rand_call, ..@hit_call, ..@remove_call, ..@free_call, ..@refresh_call

effect:                             ; the hero activates a bow or a bundle
    enter_far 4
    mov di, [HELD]
    or di, di
    jz .done
    mov bx, [di]
    cmp byte [bx + 1], BUNDLE
    je .bundle
    cmp byte [bx + 1], TORCH
    je .torch
    mov ax, di
    call aim
    jmp .done
.torch:
    call light
    jmp .done
.bundle:
    mov dl, 2                       ; a bow with room
    call find_bow
    jnz .load
    mov dl, 0
    call find_bow
    mov ax, TEXT_NO_BOW
    jz .say
    mov ax, TEXT_FULL
.say:
    call message
    jmp .done
.load:
    mov si, di
    mov di, ax
    call load
    mov bx, [si]
    test word [bx + 0x0e], 0xfffc
    jnz .done
    or byte [bx + 8], 0x10          ; empty: the game uses it up
.done:
    leave_far 0

quick:                              ; the T key
    enter_far 4
    mov dl, 1
    call find_bow
    jnz .shoot
    mov dl, 0
    call find_bow
    jnz .shoot
    mov ax, TEXT_NO_BOW
    call message
    jmp .done
.shoot:
    mov word [COST], 100            ; as long as using a wand
    call aim
.done:
    leave_far 0

aim:                                ; ax = bow: load it if it is empty, then choose a target
    push di
    push si
    mov di, ax
    mov bx, [di]
    test word [bx + 0x0e], 0xfffc
    jnz .ready
    mov ax, BUNDLE * 0x101
    mov dl, 1
    sub cx, cx
    call search
    jnz .load
    mov ax, TEXT_EMPTY
    call message
    jmp .done
.load:
    push bx                         ; where the bundle is
    mov si, ax
    call load
    pop cx
    mov bx, [si]
    test word [bx + 0x0e], 0xfffc
    jnz .ready
    call use_up
.ready:
    cmp byte [SOUND], 0
    jne .loaded
    mov byte [SOUND], 1
.loaded:
    push di
    push cs
    call target
.done:
    pop si
    pop di
    ret

use_up:                             ; si = item, cx = what it lies in
    push si
    push cx
    push word -1
farcall remove_call, REMOVE
    push si
farcall free_call, FREE
    jmp refresh

; ---- torches
light:                              ; di = bundle: light a torch or put it out
    mov bx, [di]
    cmp byte [bx + LIT], 0
    je .on
    mov byte [bx + LIT], 0
    mov byte [SOUND + 2], 10
    mov ax, TEXT_OUT
    jmp message
.on:
    push si
.other:                             ; the other bundles go into this one
    mov ax, TORCH * 0x101
    mov cx, di
    mov dl, 4
    call search
    jz .alone
    mov si, ax
    mov cx, bx
    mov bx, [si]
    mov byte [bx + LIT], 0
    mov ax, [bx + LEFT]
    mov dx, [bx + 0x0e]
    and dx, 0xfffc
    mov bx, [di]
    cmp ax, [bx + LEFT]
    jae .less
    mov [bx + LEFT], ax             ; two started torches count as one: the shorter
.less:
    mov ax, FULL_BUNDLE * 4 + 3
    sub ax, [bx + 0x0e]
    and ax, 0xfffc
    jz .alone
    cmp dx, ax
    jbe .fits
    mov dx, ax
.fits:
    add [bx + 0x0e], dx
    call price
    mov bx, [si]
    sub [bx + 0x0e], dx
    call price
    mov word [bx + LEFT], BURN
    test word [bx + 0x0e], 0xfffc
    jnz .alone                      ; full now
    call use_up
    jmp .other
.alone:
    mov bx, [di]
    mov byte [bx + LIT], 1
    pop si
    mov byte [SOUND + 2], 9
    mov ax, TEXT_LIT
    call message
    jmp refresh

torch_key:                          ; the E key
    enter_far 4
    mov ax, TORCH * 0x101
    sub cx, cx
    mov dl, 3
    call search
    jnz .have
    mov dl, 1
    call search_torch
    jnz .have
    mov ax, TEXT_NONE
    call message
    jmp .done
.have:
    mov di, ax
    mov word [COST], 50
    call light
.done:
    leave_far 0

search_torch:
    mov ax, TORCH * 0x101
    sub cx, cx
    jmp search

burn:                               ; 1 = time goes by, 0 = only look -> ax = 1 when the hero carries a burning torch
    enter_far 6
    mov dl, 3
    call search_torch
    mov di, ax
    mov cx, bx
    cmp word [bp + 6], 0
    je .answer
    mov ax, [CLOCK]
    mov dx, [CLOCK + 2]
    mov si, ax
    sub si, [BURNT]
    mov bx, dx
    sbb bx, [BURNT + 2]
    mov [BURNT], ax
    mov [BURNT + 2], dx
    jnz .long
    cmp si, LONGEST
    jbe .time
.long:
    mov si, LONGEST
.time:
    or di, di
    jz .answer
    mov bx, [di]
    mov ax, [bx + LEFT]
    sub [bx + LEFT], si
    jbe .gone
    cmp word [bx + 0x0e], 8         ; the last one of this bundle
    jae .answer
    cmp ax, LOW
    jb .answer
    cmp word [bx + LEFT], LOW
    jae .answer
    mov ax, TEXT_LOW
    call message
    jmp .answer
.gone:
    sub word [bx + 0x0e], 4
    call price
    mov word [bx + LEFT], BURN
    test word [bx + 0x0e], 0xfffc
    jnz .next
    mov si, di
    call use_up
    mov dl, 1
    call search_torch
    mov di, ax
    jz .dark
    mov bx, [di]
    mov byte [bx + LIT], 1
.next:
    mov byte [SOUND + 2], 9
    mov ax, TEXT_NEXT
    call message
    call refresh
    jmp .answer
.dark:
    mov byte [SOUND + 2], 10
    mov ax, TEXT_LAST
    call message
.answer:
    sub ax, ax
    or di, di
    jz .none
    inc ax
.none:
    leave_far 2

target:                             ; the game's "choose a target", with another line of text
    push ds
    pop ax
    nop
    inc bp
    push bp
    mov bp, sp
    push ds
    mov ds, ax
    sub sp, 2
    push word TEXT_AIM
    push word 0
farcall message_a, MESSAGE
    jmp CHOOSE

message:
    push ax
    push word 1
farcall message_b, MESSAGE
    ret

refresh:
farcall refresh_call, REFRESH
    ret

load:                               ; di = bow, si = bundle
    push bx
    push si
    mov bx, [di]
    call row
    mov dx, [cs:si + 2]
    pop si
    shl dx, 2
    sub dx, [bx + 0x0e]             ; room, in the game's quarters
    and dx, 0xfffc
    push bx
    mov bx, [si]
    mov cx, [bx + 0x0e]
    and cx, 0xfffc
    cmp cx, dx
    jbe .some
    mov cx, dx
.some:
    sub [bx + 0x0e], cx
    call price
    pop bx
    add [bx + 0x0e], cx
    call price
    mov byte [SOUND], 5
    mov ax, TEXT_LOADED
    call message
    call refresh
    pop bx
    ret

find_bow:
    mov ax, LAST_BOW * 0x100 + SHORT_BOW
    sub cx, cx
; al..ah = types, cx = this very item or 0, dl = 0 any, 1 with arrows, 2 with room, 3 a burning torch, 4 any but cx
; -> ax = item (zero flag set when there is none), bx = what it lies in
search:
    push bp
    mov bp, sp
    sub sp, 8
    push di
    push si
    mov [bp - 2], ax
    mov [bp - 4], cx
    mov [bp - 6], dl
    sub ax, ax
    mov di, [HERO]
    or di, di
    jz .out
    mov cx, 15                      ; what the hero wears and holds
    call .scan
    jnz .out
    mov bx, [HERO]
    mov bx, [bx]
    mov di, [bx + 0x3f]
    mov al, 0x0f                    ; the belt
    call .inside
    jnz .out
    mov bx, [HERO]
    mov bx, [bx]
    mov di, [bx + 0x6c]
    mov al, 0x10                    ; the pack
    call .inside
.out:
    mov bx, di
    pop si
    pop di
    mov sp, bp
    pop bp
    or ax, ax
    ret
.inside:
    or di, di
    jz .none
    mov bx, [di]
    cmp [bx], al
    jne .none
    mov cx, [bx + 0x24]
.scan:
    mov si, [di]
    add si, 0x28
    jcxz .none
.next:
    mov bx, [si + 3]
    or bx, bx
    jz .skip
    cmp word [bp - 4], 0
    je .kind
    cmp byte [bp - 6], 4
    je .another
    cmp bx, [bp - 4]
    jne .skip
    jmp short .kind
.another:
    cmp bx, [bp - 4]
    je .skip
.kind:
    push bx
    mov bx, [bx]
    cmp byte [bx], 3
    jne .no
    mov al, [bx + 1]
    cmp al, [bp - 2]
    jb .no
    cmp al, [bp - 1]
    ja .no
    mov ax, [bx + 0x0e]
    shr ax, 2
    cmp byte [bp - 6], 3
    ja .yes
    je .burning
    cmp byte [bp - 6], 1
    jb .yes
    ja .room
    or ax, ax
    jnz .yes
    jmp short .no
.burning:
    cmp byte [bx + LIT], 0
    jne .yes
    jmp short .no
.room:
    push si
    call row
    cmp ax, [cs:si + 2]
    pop si
    jb .yes
.no:
    pop bx
.skip:
    add si, 5
    loop .next
.none:
    sub ax, ax
    ret
.yes:
    pop ax
    or ax, ax
    ret

clicked:                            ; a target was chosen: row [bp-4], column [bp-6]
    mov bx, [PENDING]
    cmp bx, 0x100
    jae .bow
    jmp CLICK_RETURN
.bow:
    cmp bx, -1
    je .done
..@hook_time:                          ; Classes puts its own code at the hooks
    nop
    nop
    nop
    push bx
    push bx
    push word [bp - 4]
    push word [bp - 6]
    push cs
    call shoot
    pop bx
..@hook_after:                         ; bx = the bow, target still in [bp-4] and [bp-6]
    nop
    nop
    nop
.done:
    jmp CLICK_DONE

arrow_flight:                       ; flight number 7
    cmp word [bp + 6], 7
    je .arrow
    mov cx, [bp - 4]
    jmp FLIGHT_DRAW
.arrow:
    mov cx, 0xf2
    jmp FLIGHT_DRAW

shoot:                              ; bow, row, column
    enter_far 8
    mov ax, [ARROW_CURSOR]
    mov [CURSOR], ax
    mov ax, LAST_BOW * 0x100 + SHORT_BOW
    mov cx, [bp + 0x0a]
    mov dl, 1
    call search                     ; still ours, and with an arrow?
    jnz .have
    jmp .done
.have:
    mov bx, ax
    mov bx, [bx]
..@hook_spend:
    sub word [bx + 0x0e], 4
..@hook_spent:
    call price
    call row
    mov [bp - 6], si
    mov byte [SOUND + 1], 2
    call refresh
    lea ax, [bp + 8]
    push ax
    lea ax, [bp + 6]
    push ax
    push word 1
    push cs
    call FLIGHT
    mov al, [ROW]
    sub ah, ah
    push ax
    mov al, [COLUMN]
    push ax
    push word [bp + 8]
    push word [bp + 6]
    push word 7
    push cs
    call SHOW_FLIGHT
    mov ax, [bp + 8]
    mov dx, [bp + 6]
    call find
    jnz .somebody
    mov byte [SOUND], 4
    mov ax, TEXT_NOTHING            ; the game's own line is about a ball of fire
    call message
    jmp .done
.somebody:
    mov [bp - 8], bx
    mov bx, [bx]
    mov bx, [bx]
    push word [bx]
..@hook_aim:
    nop
    nop
    nop
farcall hit_call, HIT_ROLL
..@hook_aimed:
    nop
    nop
    nop
    or ax, ax
    jnz .hit
    push word 0
    push word [bp + 8]
    push word [bp + 6]
    mov bx, [bp - 8]
    push cs
    call miss
    jmp .done
.hit:
    mov byte [SOUND], 3
    mov si, [bp - 6]
    mov di, [cs:si + 8]
    mov cx, [cs:si + 4]
.roll:
    push cx
    push word [cs:si + 6]
farcall rand_call, RAND
    pop cx
    inc ax
    add di, ax
    loop .roll
    mov ax, [TO_DAMAGE]             ; half of what the hero adds to a blow
    cmp ax, 0
    jle .weak
    shr ax, 1
    add di, ax
.weak:
    push word 0
    push word [bp + 8]
    push word [bp + 6]
    mov cx, di
    push cs
    call strike
.done:
    leave_far 6

strike:                             ; the game's attack from the moment it arrives; cx = damage
    enter_far 0x116
    mov [bp - 0x0a], cx
    mov word [bp - 0x10], 0
    mov word [bp - 0x0c], 0         ; an ordinary weapon, no element
    mov di, TEXT_ARROW
    jmp ATTACK_HIT

miss:                               ; the same, always dodged; bx = the monster
    enter_far 0x116
    mov word [bp - 0x0a], 0
    mov word [bp - 0x10], 0
    mov word [bp - 0x0c], 0
    mov [bp - 4], bx
    mov word [bp - 6], 100
    mov di, TEXT_ARROW
    jmp ATTACK_DODGE

find:                               ; row in ax, column in dx -> bx, zero flag set when nobody is there
    shl ax, 6
    add ax, dx
    mov bx, ax
    shl bx, 1
    add bx, ax
    mov bl, [bx + MAP + 2]
    sub bh, bh
    or bx, bx
    jz .none
    shl bx, 1
    mov bx, [bx + MONSTERS]
    or bx, bx
    jz .none
    push bx
    mov bx, [bx]
    cmp word [bx], 0
    pop bx
.none:
    ret
    table
db 'TorchHook', 0                    ; for Darkness
dw torch_key, burn
db 'Bow hooks', 0                   ; places for the skills of Classes
dw ..@hook_time, ..@hook_after, ..@hook_spend, ..@hook_spent, ..@hook_aim, ..@hook_aimed, shoot, find
%endif

%ifdef PIECE_ITEMS ; ----------------------------------------------- the item segment
dw maker, slot, spend, picture
dw ..@rand_a, ..@rand_b, ..@rand_c, ..@rand_d, ..@rand_e

maker:                              ; in the item maker: category si, type [bp+8], flags [bp+6], level [bp+0xc]
    cmp si, 3
    jne .weapon
    mov ax, [bp + 8]
    cmp ax, SHORT_BOW
    jb .other
    cmp ax, TORCH
    ja .other
    jmp .make
.weapon:
    cmp si, 6
    jne .other
    cmp word [bp + 8], 0            ; any weapon will do?
    jne .other
    test byte [bp + 6], 0x41        ; not the broken one
    jnz .other
    push word 100
farcall rand_a, RAND
%if WITH_BOWS
    cmp ax, 14
    jb .ours
%endif
%if WITH_TORCHES
    cmp ax, 86
    jb .other
    cmp byte [DARK], 2
    je .other
    mov ax, TORCH
    jmp .make
%endif
.other:
    cmp si, 0x10
    je .special
    jmp MAKER_RETURN
.special:
    jmp MAKER_SPECIAL
.ours:
    push word 100
farcall rand_b, RAND
    cmp ax, 50
    mov ax, BUNDLE
    jb .make
    mov ax, 1
    cmp word [bp + 0x0c], 4
    jb .tier
    inc ax
    cmp word [bp + 0x0c], 9
    jb .tier
    inc ax
.tier:
    push ax
farcall rand_c, RAND
    add ax, SHORT_BOW
.make:
    push ax
    push word [bp + 0x0c]
    push word 3
    push word 1
    push word 0x40
    push cs
    call MAKER
    pop dx
    or ax, ax
    jz .failed
    push ax
    mov bx, ax
    mov bx, [bx]
    mov [bx + 1], dl
    mov byte [bx + 8], 0x24         ; can be activated, has charges
    or byte [bx + 9], 3
    mov byte [bx + 0x16], SHOOT
    mov word [bx + 0x1a], 0
    mov ax, FULL_BUNDLE
    cmp dl, BUNDLE
    je .arrows
    jb .bow
    mov word [bx + LEFT], BURN
    mov ax, TORCHES
    test byte [bp + 6], 0x40
    jnz .arrows
    push bx
    push word 3
farcall rand_e, RAND
    pop bx
    inc ax                          ; found ones: one to three
    jmp short .arrows
.bow:
    push bx
    push word 11
farcall rand_d, RAND
    pop bx
    add ax, 10
.arrows:
    shl ax, 2
    mov [bx + 0x0e], ax
    call price
    pop ax
.failed:
    jmp MAKER_DONE

slot:                               ; which item does the menu mean? bx = number
    cmp bx, PACK_SLOT
    jae .pack
    cmp bx, 0x0f
    jae .belt
    jmp SLOT_WORN
.belt:
    jmp SLOT_BELT
.pack:
    sub bx, PACK_SLOT
    mov si, [HERO]
    mov si, [si]
    mov si, [si + 0x6c]
    or si, si
    jz .gone
    mov [bp - 0x0c], si
    mov si, [si]
    cmp bx, [si + 0x24]
    jae .gone
    mov ax, bx
    shl bx, 2
    add bx, ax
    mov ax, [bx + si + 0x2b]
    mov [bp - 0x0a], ax
    or ax, ax
    jz .gone
    mov bx, ax
    mov bx, [bx]
    cmp byte [bx], 3
    jne .gone
    cmp byte [bx + 1], SHORT_BOW
    jb .gone
    jmp SLOT_FOUND
.gone:
    jmp USE_END

spend:                              ; arrows are spent when they fly, not when the hero takes aim
    cmp byte [di], 3
    jne .other
    cmp byte [di + 1], SHORT_BOW
    jae .bow
.other:
    test word [si + 2], 0xfffc
    jnz .charged
    jmp SPEND_EMPTY
.charged:
    jmp SPEND_ONE
.bow:
    jmp SPEND_DONE

picture:                            ; si = record
    cmp byte [si + 1], SHORT_BOW
    jae .bow
    test byte [si + 9], 1
    jnz .known
    jmp PICTURE_UNKNOWN
.known:
    jmp PICTURE_KNOWN
.bow:
    mov cl, [si + 1]
    sub ch, ch
    add cx, ICONS - SHORT_BOW
    cmp byte [si + 1], TORCH
    jne .shown
    cmp byte [si + LIT], 0
    je .shown
    inc cx                          ; burning
.shown:
    jmp PICTURE_LOAD
    table
%endif

%ifdef PIECE_NAMES ; ----------------------------------------------- the name and weight segment
dw weight, name

weight:                             ; di = record, results through [bp+8] and [bp+6]
    cmp byte [di], 3
    jne .other
    mov al, [di + 1]
    sub al, SHORT_BOW
    jae .bow
.other:
    mov bx, [bp + 8]
    jmp WEIGHT_RETURN
.bow:
    cbw
    mov si, ax
    shl si, 2
    mov ax, [cs:si + weights]
    mov bx, [bp + 8]
    mov [bx], ax
    mov word [bx + 2], 0
    mov ax, [cs:si + weights + 2]
    mov bx, [bp + 6]
    mov [bx], ax
    mov word [bx + 2], 0
    jmp WEIGHT_DONE
weights:
    dw 900, 3000, 1300, 4500, 900, 4000, 600, 1500, 900, 2500

name:                               ; si = 4 * type
    cmp si, 4 * SHORT_BOW
    jae .bow
    add si, NAMES
    jmp NAME_RETURN
.bow:
    add si, .texts - 4 * SHORT_BOW
    jmp NAME_RETURN
.texts:
    dw TEXTS + 4, TEXTS, TEXTS + 4, TEXTS + 1, TEXTS + 4, TEXTS + 2, TEXTS + 5, TEXTS + 3, TEXTS + 5, TEXTS + 13
%endif

%ifdef PIECE_EFFECT ; ---------------------------------------------- the effect segment
dw unknown
dw ..@core_call
unknown:
    cmp cx, SHOOT
    jne .no
farcall core_call, CORE_EFFECT
.no:
    jmp EFFECT_DONE
%endif

%ifdef PIECE_KEYS ; ------------------------------------------------ the command segment
dw command, key, torch_key
dw ..@core_call, ..@torch_call
COMMAND equ 0x5b
TORCH_COMMAND equ 0x5e
command:
    cmp si, COMMAND
    jne .no
farcall core_call, CORE_QUICK
.no:
    cmp si, TORCH_COMMAND
    jne .other
farcall torch_call, CORE_TORCH
.other:
    jmp COMMAND_DONE
key:
    mov ax, COMMAND
    jmp KEY_DONE
torch_key:
    mov ax, TORCH_COMMAND
    jmp KEY_DONE
%endif

%ifdef PIECE_MENU ; ------------------------------------------------ the Activate menu
dw menu
menu:                               ; after the worn things and the belt: bows and arrows in the pack
    cmp word [bp - 0x0e], 24
    jae .done
    mov ax, [bp - 8]
    sub ax, PACK_SLOT
    jae .pack
    sub ax, ax
.pack:
    mov bx, [HERO]
    mov bx, [bx]
    mov bx, [bx + 0x6c]
    or bx, bx
    jz .done
    mov bx, [bx]
    cmp byte [bx], 0x10
    jne .done
    mov si, ax
    shl si, 2
    add si, ax
    lea si, [bx + si + 0x28]
.next:
    cmp ax, [bx + 0x24]
    jae .done
    mov di, [si + 3]
    or di, di
    jz .skip
    mov di, [di]
    cmp byte [di], 3
    jne .skip
    cmp byte [di + 1], SHORT_BOW
    jae .show
.skip:
    add si, 5
    inc ax
    jmp .next
.show:
    add ax, PACK_SLOT
    mov [bp - 8], ax
    lea ax, [si + 5]
    mov [bp - 0x0a], ax
    sub di, di
    jmp MENU_ITEM                   ; comes back here after this one
.done:
    mov si, [bp - 0x12]
    mov di, [bp - 0x0e]
    jmp MENU_RETURN
%endif

%ifdef PIECE_SHOPS ; ----------------------------------------------- the shops
dw first, refill, buys
dw ..@maker_call, ..@add_call, ..@free_call
first:                              ; a new shop: a bow and arrows wherever weapons are sold
%if WITH_BOWS
    mov ax, SHORT_BOW
    mov bx, [bp - FIRST_BOX]
    call add
    mov ax, BUNDLE
    mov bx, [bp - FIRST_BOX]
    call add
%endif
%if WITH_TORCHES
    mov bx, [bp - FIRST_BOX]
    call torches
    mov bx, [bp - FIRST_BOX]
    call torches
%endif
    mov ax, [bp - FIRST_BOX]
    jmp FIRST_RETURN
refill:                             ; new goods: arrows too
    cmp word [bp - 0x10], 0
    jle .no
%if WITH_BOWS
    mov ax, BUNDLE
    mov bx, [bp - 0x0e]
    call add
%endif
%if WITH_TORCHES
    mov bx, [bp - 0x0e]
    call torches
%endif
.no:
    pop si
    pop di
    dec bp
    jmp REFILL_RETURN
buys:                               ; bx = 22 * shop + category; who sells weapons also buys bows, arrows and torches
    mov al, [cs:bx + GOODS]
    cmp byte [bp + 8], 3
    jne .no
    cmp byte [bp + 6], SHORT_BOW
    jb .no
    or al, [cs:bx + GOODS + 3]
.no:
    jmp BUYS_RETURN
torches:
    cmp byte [DARK], 2
    mov ax, TORCH
    jne add
    ret
add:                                ; ax = type, bx = the shop's goods
    push si
    push di
    or bx, bx
    jz .done
    mov di, bx
    push ax
    mov ax, 22
    mul word [bp + 6]
    mov bx, ax
    pop ax
    cmp byte [cs:bx + GOODS + 6], 0
    je .done
    push word 1
    push word 3
    push ax
    push word 0x40
farcall maker_call, MAKER
    or ax, ax
    jz .done
    mov si, ax
    push si
    push di
    push word -1
    push word 0
farcall add_call, ADD
    or ax, ax
    jnz .done
    push si
farcall free_call, FREE
.done:
    pop di
    pop si
    ret
%endif

%ifdef PIECE_RECHARGE ; -------------------------------------------- recharging and wear
dw used, recharged
used:                               ; si = record that lost a charge: bows set their own price
    cmp byte [si], 3
    jne .other
    cmp byte [si + 1], SHORT_BOW
    jae .bow
    jmp USED_WAND
.other:
    jmp USED_RETURN
.bow:
    jmp USED_DONE
recharged:
    cmp byte [si], 3
    jne .other
    cmp byte [si + 1], SHORT_BOW
    jae .bow
    jmp RECHARGE_WAND
.other:
    jmp RECHARGE_STAFF
.bow:
    jmp RECHARGE_DONE
%endif

db 'Bows 1', 0
