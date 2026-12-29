; Classes and skills: one source, assembled once for every game segment it adds code to (PIECE).
BITS 16
CPU 286
org ORIGIN

MAGIC     equ 0x5243
CLASS     equ STATE + 2             ; 0 Adventurer, 1 Warrior, 2 Rogue, 3 Ranger, 4 Mage, 5 Priest
POINTS    equ STATE + 3
PAID      equ STATE + 4             ; highest level that gave a skill point; 0 = not set up yet
GRACE     equ STATE + 5             ; level on which Divine Grace was last used
SKILLS    equ STATE + 6             ; 25 ranks
ATTR      equ STATE + 0x1f          ; attribute points
SOUND     equ STATE + 0x88          ; read by Enhanced Audio
SNEAK     equ STATE + 0x60          ; not saved from here on
AUTO      equ STATE + 0x61
SELECTED  equ STATE + 0x62
PAGE      equ STATE + 0x63          ; the Skills window: 0 skills, 1 attributes
HDLG      equ STATE + 0x64
ARGS      equ STATE + 0x66         ; five words
CHOSEN    equ STATE + 0x7e          ; the class picked for the next hero

WARRIOR equ 1
ROGUE   equ 2
RANGER  equ 3
MAGE    equ 4
PRIEST  equ 5

WEAPON_TRAINING equ 0
TOUGHNESS       equ 1
ARMOR_MASTERY   equ 2
HEAVY_BLOW      equ 3
SECOND_STRIKE   equ 4
QUICK_FEET      equ 5
SHARP_SENSES    equ 6
TREASURE_HUNTER equ 7
BACKSTAB        equ 8
EVASION         equ 9
MARKSMAN        equ 10
ARROW_SAVER     equ 11
STRONG_BACK     equ 12
QUICK_SHOT      equ 13
DOUBLE_SHOT     equ 14
DEEP_MIND       equ 15
THRIFT          equ 16
SPELL_POWER     equ 17
MEDITATION      equ 18
ARCANE_MASTERY  equ 19
HEALING_HANDS   equ 20
VIGOR           equ 21
FORTITUDE       equ 22
TURN_UNDEAD     equ 23
DIVINE_GRACE    equ 24

%macro farcall 2
    db 0x9a
    dw %2
..@%1: dw 0xffff
%endmacro
%macro wincall 1
    db 0x9a
..@%1: dw 0xffff, 0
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
%macro say 1
    push word %1
    call message
%endmacro
%macro have 1                       ; ax = rank of the skill, zero flag set when it is not learned
    mov ax, %1
    call rank
%endmacro

%ifdef PIECE_CORE ; ------------------------------------------------ shared rules
; far entries, registers in and out as noted
dw e_level, e_cost, e_thrift, e_power, e_blow, e_turn, e_second, e_hurt, e_evade, e_heal, e_regen, e_mana
dw e_chance, e_coins, e_carry, e_step, e_new, e_loaded, e_create, e_pick, e_skills, e_time, e_double, e_save, e_aim, e_look_new, e_look
dw ..@rand_call, ..@message_call, ..@group_call, ..@search_call, ..@capacity_call, ..@cost_call, ..@update_a, ..@update_b
dw ..@make_call, ..@insert_call, ..@insert_pack, ..@wear_call, ..@burden_call, ..@shape_call
dw ..@learn_call, ..@raise_call, ..@capacity_raise, ..@proc_segment
dw ..@w_make, ..@w_dialog, ..@w_free, ..@w_end, ..@w_text, ..@w_send, ..@w_item, ..@w_enable, ..@w_print
dw ..@w_scroll, ..@w_add, ..@w_get, ..@w_get_bar, ..@w_show
dw ..@w_load, ..@w_icon, ..@w_write, ..@w_post, ..@w_pick, ..@w_stock, ..@w_pen, ..@w_drop, ..@w_box, ..@w_fill, ..@w_move, ..@w_line, ..@w_ink, ..@w_clear, ..@w_range, ..@w_click

rank:                               ; ax = skill -> ax = rank; keeps the rest
    push bx
    mov bx, ax
    sub ax, ax
    cmp word [STATE], MAGIC
    jne .out
    mov al, [bx + SKILLS]
.out:
    pop bx
    or ax, ax
    ret

is_class:                           ; al = class -> zero flag set when the hero is one
    cmp word [STATE], MAGIC
    jne .out
    cmp al, [CLASS]
.out:
    ret

roll:                               ; ax = n -> ax = 0..n-1; keeps the rest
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

chance:                             ; ax = percent -> carry when it happens; ax is lost
    push dx
    mov dx, ax
    mov ax, 100
    call roll
    cmp ax, dx
    pop dx
    ret

portion:                            ; ax = amount, dx = percent -> ax = that part, rounded by chance; dx is lost
    push bx
    mul dx
    push dx
    push ax
    mov ax, 100
    call roll
    pop bx
    pop dx
    add ax, bx
    adc dx, 0
    mov bx, 100
    div bx
    pop bx
    ret

message:                            ; one text on the stack; keeps every register
    push bp
    mov bp, sp
    pusha
    push es
    push word [bp + 4]
    push word 0
farcall message_call, MESSAGE
    pop es
    popa
    pop bp
    ret 2

e_level:                            ; the hero gains a level
    pusha
    push es
    inc word [LEVEL]
    cmp word [STATE], MAGIC
    jne .done
    mov al, [LEVEL]
    cmp byte [PAID], 0
    je .done
    cmp al, [PAID]
    jbe .done                       ; a level won back after it was drained
    mov [PAID], al
    inc byte [POINTS]
    add byte [ATTR], 2
    have TOUGHNESS
    call every_second
    mov dx, ax
    add [HP], dx
    add [HP + 2], dx
    have DEEP_MIND
    call every_second
    mov dx, ax
    mov al, MAGE
    call is_class
    jne .wise
    add dx, 3
.wise:
    add [MANA], dx
    add [MANA + 2], dx
    say TEXT_POINT
.done:
    pop es
    popa
    retf

every_second:                       ; ax = rank -> ax, or 0 when the new level is odd
    test byte [LEVEL], 1
    jz .even
    sub ax, ax
.even:
    ret

e_cost:                             ; ax = mana for a spell -> ax
    push dx
    mov dx, ax
    cmp dx, [MANA]
    jg .pay                         ; luck does not help without the mana, or trying again would cost nothing
    push cx
    have ARCANE_MASTERY
    imul cx, ax, 15
    mov al, MAGE
    call is_class
    jne .other
    add cx, 45
.other:
    mov ax, cx
    pop cx
    call chance
    jnc .pay
    sub dx, dx
    mov al, MAGE
    call is_class
    je .pay                         ; too often to tell every time
    say TEXT_FREE
.pay:
    mov ax, dx
    pop dx
    retf

e_thrift:                           ; si = spell record, its cost was just worked out
    cmp byte [si + 4], 0xfe
    jae .out
    push ax
    have THRIFT
    jz .keep
    mov ah, [si + 4]                ; never less than half
    inc ah
    shr ah, 1
    sub [si + 4], al
    cmp [si + 4], ah
    jge .keep
    mov [si + 4], ah
.keep:
    pop ax
.out:
    retf

e_power:                            ; in the frame of the game's attack spell: damage [bp-0xa], splash [bp-0x10], di = its name
    pusha
    cmp di, TEXT_ARROW
    je .arrow
    have SPELL_POWER
    jz .done
    mov bx, ax
    mov ax, [bp - 0x0a]
    call .more
    add [bp - 0x0a], ax
    mov ax, [bp - 0x10]
    call .more
    add [bp - 0x10], ax
    jmp short .done
.more:
    mov dx, bx
    imul dx, dx, 20
    call portion
    ret
.arrow:
    have MARKSMAN
    shl ax, 1
    add [bp - 0x0a], ax
.done:
    popa
    retf

e_blow:                             ; di = damage of a blow -> di
    pusha
    mov cl, [SNEAK]
    mov byte [SNEAK], 0
    or cl, cl
    jz .seen
    have BACKSTAB
    imul dx, ax, 50
    mov al, ROGUE
    call is_class
    jne .other
    add dx, 50
.other:
    or dx, dx
    jz .seen
    mov ax, di
    call portion
    add di, ax
    say TEXT_BEHIND
.seen:
    have HEAVY_BLOW
    jz .done
    imul ax, ax, 6
    call chance
    jnc .done
    shl di, 1
    say TEXT_HEAVY
.done:
    mov bp, sp
    mov [bp], di                    ; popa hands it back
    popa
    retf

e_turn:                             ; si = the monster, [bp+0xc] = damage it is about to take
    pusha
    have TURN_UNDEAD
    jz .done
    imul dx, ax, 25
    push dx
    push si
    push word 0x20
farcall group_call, GROUP
    pop dx
    or ax, ax
    jz .done
    mov ax, [bp + 0x0c]
    call portion
    add [bp + 0x0c], ax
.done:
    popa
    retf

e_second:                           ; ax = 1 when the hero strikes again
    have SECOND_STRIKE
    jz .no
    mov ax, 10
    call chance
    mov ax, 0
    jnc .no
    say TEXT_SECOND
    inc ax
.no:
    retf

e_hurt:                             ; [bp+8] = damage to the hero
    pusha
    mov di, [bp + 8]
    cmp di, 1
    jle .take
    have FORTITUDE
    jz .take
    imul dx, ax, 5
    mov ax, di
    call portion
    sub di, ax
.take:
    sub [HP], di
    cmp word [HP], 0
    jg .done
    have DIVINE_GRACE
    jz .done
    mov al, [LEVEL]
    cmp al, [GRACE]
    je .done
    mov [GRACE], al
    mov ax, [HP + 2]
    sar ax, 2
    inc ax
    mov [HP], ax
    say TEXT_GRACE
.done:
    popa
    retf

e_evade:                            ; ax = 1 when a blow at the hero goes wide
    push dx
    have EVASION
    imul dx, ax, 15
    mov al, ROGUE
    call is_class
    jne .other
    add dx, 15
.other:
    mov ax, dx
    pop dx
    call chance
    mov ax, 0
    adc ax, ax
    retf

e_heal:                             ; si = hit points to be healed -> si
    pusha
    have HEALING_HANDS
    imul dx, ax, 10
    mov al, PRIEST
    call is_class
    jne .other
    add dx, 10
.other:
    mov ax, si
    call portion
    add si, ax
    mov bp, sp
    mov [bp + 2], si
    popa
    retf

e_regen:                            ; di = hit points coming back -> ax = this and what Vigor adds, less di
    push dx
    have VIGOR
    imul dx, ax, 25
    mov ax, di
    call portion
    add ax, [HP]
    pop dx
    retf

e_mana:                             ; one point of mana comes back
    push ax
    inc word [MANA]
    have MEDITATION
    jz .out
    imul ax, ax, 50
    call chance
    jnc .out
    mov ax, [MANA + 2]
    cmp [MANA], ax
    jge .out
    inc word [MANA]
.out:
    pop ax
    retf

e_chance:                           ; ax = percent to find each hidden thing next to the hero -> ax
    push dx
    mov dx, ax
    have SHARP_SENSES
    imul ax, ax, 10
    cmp byte [AUTO], 0
    mov byte [AUTO], 0
    jne .walking
    add ax, dx
.walking:
    pop dx
    retf

e_step:                             ; the hero has moved
    have SHARP_SENSES
    jz .out
    pusha
    push es
    mov byte [AUTO], 1
farcall search_call, AUTO_SEARCH
    mov byte [AUTO], 0
    pop es
    popa
.out:
    retf

e_coins:                            ; ax = percent of coins to find -> ax
    push dx
    mov dx, ax
    have TREASURE_HUNTER
    imul ax, ax, 20
    add ax, dx
    pop dx
    retf

e_carry:                            ; [bp-6] = what the hero can carry (long)
    have STRONG_BACK
    push dx
    mov dx, 5000
    mul dx
    add [bp - 6], ax
    adc [bp - 4], dx
    pop dx
    retf

e_time:                             ; the time a shot takes
    pusha
    have QUICK_SHOT
    imul ax, ax, 10
    mov dx, 100
    sub dx, ax
    mov ax, [COST]
    call portion
    mov [COST], ax
    popa
    retf

e_double:                           ; ax = 1 when a second arrow follows
    have DOUBLE_SHOT
    jz .no
    mov ax, 25
    call chance
    mov ax, 0
    jnc .no
    say TEXT_DOUBLE
    inc ax
.no:
    retf

e_save:                             ; ax = 1 when the arrow can be used again
    have ARROW_SAVER
    jz .no
    imul ax, ax, 15
    call chance
    mov ax, 0
    adc ax, ax
.no:
    retf

e_aim:                              ; ax = what the hero adds to hit with bows
    have MARKSMAN
    push dx
    imul dx, ax, 10
    mov al, RANGER
    call is_class
    jne .other
    add dx, 10
.other:
    mov ax, dx
    pop dx
    retf

e_loaded:                           ; after loading: a hero from before Classes gets the points they missed
    cmp byte [PAID], 0
    jne .out
    mov al, [LEVEL]
    mov [PAID], al
    add al, 2                       ; what an Adventurer of that level would have had
    mov [POINTS], al
    sub al, 3
    shl al, 1
    mov [ATTR], al
.out:
    retf

; ---- a new hero
gear:                               ; for each class: spell, then slot, category, type ... 0xff
    dw .none, .warrior, .rogue, .ranger, .mage, .priest
.none:    db 0xff, 0xff
.warrior: db 5, 0, 7, 1, 5, 8, 1, 0xff          ; Shield; leather armor, small wooden shield
.rogue:   db 4, 0, 7, 1, 11, 12, 1, 0xff        ; Phase Door; leather armor, cloak
.ranger:  db 1, 0, 7, 1, 0x80, 3, 0x15, 0x80, 3, 0x18, 0xff ; Detect Objects; leather armor, bow, arrows
.mage:    db 3, 11, 12, 1, 0xff                 ; Magic Arrow; cloak
.priest:  db 0, 5, 8, 1, 0xff                   ; Heal Minor Wounds; small wooden shield
%if PART = 1
coins:    dw 1500, COINS_WARRIOR, COINS_ROGUE, COINS_RANGER, COINS_MAGE, COINS_PRIEST
%else
weapons:  db 0, 7, 2, 2, 2, 8       ; no hero has a weapon yet in the second part
%endif

e_new:                              ; the hero exists, with a pack; ax = first coins -> ax
    enter_far 4
    push es
    mov al, [CHOSEN]
    cmp al, 5
    jbe .known
    mov al, 0
.known:
    mov [CLASS], al
    mov byte [PAID], 1
    mov byte [POINTS], 1
    sub ah, ah
    mov bx, ax
    or ax, ax
    jnz .class
    mov byte [POINTS], 3
    jmp short .no_skill
.class:                             ; the first step of the first skill of the class
    push ax
    push bx
    mov ah, 5
    dec al
    mul ah
    mov si, ax
    inc byte [si + SKILLS]
    call learned
    pop bx
    pop ax
.no_skill:
    cmp al, WARRIOR
    jne .no_warrior
    inc word [TO_DAMAGE]
    inc word [HP]
    inc word [HP + 2]
.no_warrior:
    cmp al, MAGE
    jne .no_mage
    add word [MANA], 3
    add word [MANA + 2], 3
.no_mage:
%if PART = 2
    push bx
    mov al, [cs:bx + weapons]
    or al, al
    jz .bare
    mov cl, al
    mov ch, 6
    mov dl, 2
    call .give
.bare:
    pop bx
%endif
    shl bx, 1
    push word [cs:bx + gear]
%if PART = 1
    mov ax, [cs:bx + coins]
    mov [bp - 4], ax
%endif
    pop si
    mov al, [cs:si]
    inc si
    cmp al, 0xff
    je .things
    sub ah, ah
    push ax
farcall learn_call, 0               ; the game's own way: known, on the toolbar and told
.things:
    mov dl, [cs:si]
    cmp dl, 0xff
    je .done
    mov ch, [cs:si + 1]
    mov cl, [cs:si + 2]
    add si, 3
    call .give
    jmp .things
.done:
farcall cost_call, SPELL_COSTS
farcall burden_call, BURDEN
    pop es
    mov ax, [bp - 4]
    leave_far 0

.give:                              ; ch, cl = category and type, dl = slot, 0x80 = into the pack
    push si
    push dx
    mov al, ch
    sub ah, ah
    mov bl, cl
    sub bh, bh
    push word 0
    push ax
    push bx
    push word 1
farcall make_call, MAKER
    pop dx
    or ax, ax
    jz .failed
    mov si, ax
    mov bx, [si]
    or byte [bx + 9], 1
    test dl, 0x80
    jnz .pack
    sub dh, dh
    push dx
    push si
    push word [HERO]
    push dx
    push word 1
farcall insert_call, INSERT
    pop dx
    push si
    push dx
farcall wear_call, WEAR
    jmp short .failed
.pack:
    mov bx, [HERO]
    mov bx, [bx]
    push si
    push word [bx + 0x6c]
    push word -1
    push word 1
farcall insert_pack, INSERT
.failed:
    pop si
    ret

; ---- choosing a class
class_names:  dw n0, n1, n2, n3, n4, n5
n0: db 'Adventurer', 0
n1: db 'Warrior', 0
n2: db 'Rogue', 0
n3: db 'Ranger', 0
n4: db 'Mage', 0
n5: db 'Priest', 0
class_lines:  dw l0, l1, l2, l3, l4, l5
l0: db 'Set your own attributes and start with 3 skill points instead of 1.', 0
l1: db 'Short sword, armor, shield and Weapon Training. Your blows do 1 more damage.', 0
l2: db 'Leather armor, cloak and Quick Feet. 15% of the blows at you miss, and you hurt monsters more that have not noticed you.', 0
l3: db 'Short bow, arrows, leather armor and Marksman. You hit more often with every bow.', 0
l4: db 'A cloak and Deep Mind. Almost half of your spells cost no mana, and you gain 3 more mana at every level.', 0
l5: db 'Mace, shield and Healing Hands. Everything that heals you works better.', 0
starts:                             ; Strength, Intelligence, Constitution, Dexterity: 230 points in all, for everybody
    db 45, 45, 45, 45               ; and 50 to hand out
    db 64, 40, 66, 60
    db 64, 38, 62, 66
    db 60, 40, 60, 70
    db 36, 72, 56, 66
    db 50, 66, 64, 50
CLASS_BOX  equ 0x120
CLASS_LINE equ 0x121

send:                               ; bx = control, cx = message, dx = its word -> ax; the dialog is in HDLG
    push word [HDLG]
    push bx
    push cx
    push dx
    push word 0
    push word 0
wincall w_send
    ret

put:                                ; bx = control, dx:ax = text
    push word [HDLG]
    push bx
    push dx
    push ax
wincall w_text
    ret

print:                              ; bx = control, dx = format, its words in ARGS
    push bp
    mov bp, sp
    sub sp, 0x60
    push bx
    push word [ARGS + 8]
    push word [ARGS + 6]
    push word [ARGS + 4]
    push word [ARGS + 2]
    push word [ARGS]
    push cs
    push dx
    push ss
    lea ax, [bp - 0x60]
    push ax
wincall w_print
    add sp, 18
    pop bx
    mov dx, ss
    lea ax, [bp - 0x60]
    call put
    mov sp, bp
    pop bp
    ret

portrait:                           ; the dialog shows its picture again, as after a click on Male or Female
    push word [HDLG]
    push word 0x111                 ; WM_COMMAND
    mov ax, 0xb5
    cmp byte [GENDER], 1
    cmc
    adc ax, 0
    push ax
    push word 0
    push word 0
wincall w_click
    ret

e_look_new:                         ; ax = -1 man, 0 woman -> dx:ax = the picture of the hero being made
    push bx
    mov bl, [CHOSEN]
    jmp short looks
e_look:                             ; the same for the hero of this game
    push bx
    mov bl, 1
    cmp word [STATE], MAGIC
    jne looks
    mov bl, [CLASS]
looks:
    sub dx, dx
    inc ax                          ; 0 man, 1 woman
    cmp bl, 5
    ja .game
    cmp bl, 1                       ; the Warrior is the game's own hero
    je .game
    jb .first
    dec bl
.first:
    sub bh, bh
    shl bx, 1
    add ax, bx
    add ax, HERO_ICONS
    pop bx
    retf
.game:
    add ax, 0x143
    pop bx
    retf

e_create:                           ; hDlg on the stack: the dialog has just been filled
    enter_far 2
    mov ax, [bp + 6]
    mov [HDLG], ax
    sub si, si
.next:
    push ax
    push word CLASS_BOX
    push word 0x403                 ; CB_ADDSTRING
    push word 0
    push cs
    push word [cs:si + class_names]
wincall w_add
    mov ax, [HDLG]
    inc si
    inc si
    cmp si, 12
    jb .next
    mov byte [CHOSEN], 0
    mov bx, CLASS_BOX
    mov cx, 0x40e                   ; CB_SETCURSEL
    sub dx, dx
    call send
    mov bx, CLASS_LINE
    mov dx, cs
    mov ax, l0
    call put
    call portrait
    leave_far 2

e_pick:                             ; hDlg, notification
    enter_far 4
    mov ax, [bp + 8]
    mov [HDLG], ax
    cmp word [bp + 6], 1            ; CBN_SELCHANGE
    jne .done
    mov bx, CLASS_BOX
    mov cx, 0x407                   ; CB_GETCURSEL
    sub dx, dx
    call send
    cmp ax, 5
    ja .done
    mov [CHOSEN], al
    mov si, ax
    shl si, 1
    mov bx, CLASS_LINE
    mov dx, cs
    mov ax, [cs:si + class_lines]
    call put
    call portrait
    mov word [POOL], 50             ; only an Adventurer moves the bars
    or si, si
    jz .free
    mov word [POOL], 0
.free:
    shl si, 1
    mov ax, [cs:si + starts]
    mov [STATS], ax
    mov ax, [cs:si + starts + 2]
    mov [STATS + 2], ax
    sub si, si
.bar:
    mov al, [si + STATS]
    cbw
    mov di, ax
    lea bx, [si + 0x9e]
    mov cx, 0x400
    mov dx, ax
    call send
    push word [HDLG]
    lea ax, [si + 0xfb]
    push ax
wincall w_item
    push ax
    push word 2
    mov ax, 100
    sub ax, di
    push ax
    push word 1
wincall w_scroll
    lea bx, [si + 0xfb]
    sub cx, cx
    cmp byte [CHOSEN], 0
    jne .fixed
    mov cl, 5
.fixed:                             ; arrows only where there is something to choose
    push cx
    push word [HDLG]
    push bx
wincall w_get_bar
    pop cx
    push ax
    push cx
wincall w_show
    inc si
    cmp si, 4
    jb .bar
    mov bx, 0xe3
    mov cx, 0x400
    mov dx, [POOL]
    call send
.done:
    leave_far 4

enable:                             ; bx = control, cx = 1 on, 0 off
    push cx
    push word [HDLG]
    push bx
    call control
    pop cx
    push ax
    push cx
wincall w_enable
    ret

; ---- the skills window
FIRST    equ 0x200                  ; 25 pictures, then the names of the five classes
FRAMES   equ 0x220
YOU      equ 0x230
LEFT     equ 0x231
TELL     equ 0x232
PRICE    equ 0x233
LEARN    equ 0x234
ATTR_LINE equ 0x235
RAISE    equ 0x236                  ; four buttons
VOICE    equ 0x23a
SWITCH   equ 0x23b                  ; to the other page
VALUES   equ 0x240                  ; four numbers
BARS     equ 0x250                  ; four of the game's own bars
PICTURES equ 0x0a20

e_skills:
    enter_far 8
    db 0xb8                         ; mov ax, segment of the dialog procedure
..@proc_segment: dw 0xffff
    push ax
    push word skill_dialog
    push word [INSTANCE]
wincall w_make
    mov [bp - 6], ax
    mov [bp - 4], dx
    or ax, dx
    jz .out
    mov byte [PAGE], 0
    mov byte [SELECTED], 0
.page:
    push word [INSTANCE]
    push word 0
    mov al, [PAGE]
    sub ah, ah
    add ax, DIALOG
    push ax
    push word [WINDOW]
    push word [bp - 4]
    push word [bp - 6]
wincall w_dialog
    cmp ax, 3                       ; the other page
    jne .closed
    xor byte [PAGE], 1
    jmp .page
.closed:
    push word [bp - 4]
    push word [bp - 6]
wincall w_free
    push word 0
farcall update_a, UPDATE
    push word 1
farcall update_b, UPDATE
.out:
    leave_far 0

skill_dialog:                       ; ax = our data segment, from the instance thunk
    inc bp
    push bp
    mov bp, sp
    push ds
    mov ds, ax
    sub sp, 2
    push di
    push si
    mov ax, [bp + 0x0c]
    cmp ax, 0x110
    je .init
    cmp ax, 0x111
    je .command
    cmp ax, 0x2b
    jne .no
    les bx, [bp + 6]
    call draw_skill
    jmp .yes
.no:
    sub ax, ax
    jmp .out
.init:
    mov ax, [bp + 0x0e]
    mov [HDLG], ax
    cmp byte [PAGE], 0
    jne .bars
    mov si, 1
.frame:
    mov bx, si
    mov dx, tree_format
    shl bx, 1
    mov ax, [cs:bx + class_names]
    mov [ARGS], ax
    mov [ARGS + 2], cs
    lea bx, [si + FRAMES - 1]
    call print
    inc si
    cmp si, 6
    jb .frame
    call describe
    jmp .yes
.bars:                              ; as Character Creation sets them up
    sub si, si
.bar:
    push word [bp + 0x0e]
    lea ax, [si + BARS]
    push ax
    push word 0x401
    push word 7
    push word 0
    push word 100
wincall w_range
    inc si
    cmp si, 4
    jb .bar
    call describe
    jmp .yes
.command:
    mov ax, [bp + 0x0a]
    cmp ax, 2
    jbe .close
    cmp ax, SWITCH
    je .switch
    cmp ax, LEARN
    je .learn
    mov si, ax
    sub si, RAISE
    cmp si, 4
    jb .raise
    sub ax, FIRST
    cmp ax, 25
    jae .no
    call select
    jmp .yes
.switch:
    mov ax, 3
    jmp .end
.close:
    sub ax, ax
.end:
    push word [bp + 0x0e]
    push ax
wincall w_end
    jmp .yes
.raise:                             ; si = attribute
    cmp byte [ATTR], 0
    je .yes
    cmp byte [si + BASE], 100
    jge .yes
    dec byte [ATTR]
    lea ax, [si + 4]
    push ax
    push word 1
    push word 1                     ; for good
    push word 1
farcall raise_call, RAISE_ATTRIBUTE
farcall capacity_raise, CAPACITY
    call describe
    jmp .yes
.learn:
    call price                      ; ax = points, dx = ranks still missing
    or dx, dx
    jnz .yes
    or ax, ax
    jz .yes
    cmp [POINTS], al
    jb .yes
    sub [POINTS], al
    mov bl, [SELECTED]
    sub bh, bh
    mov si, bx
    inc byte [si + SKILLS]
    mov byte [SOUND + 3], 8
    call learned
    call redraw                     ; one more step may open the ones below
    call describe
.yes:
    mov ax, 1
.out:
    pop si
    pop di
    dec bp
    dec bp
    mov sp, bp
    pop ds
    pop bp
    dec bp
    retf 10

select:                             ; al = skill: the one looked at
    cmp al, [SELECTED]
    je describe
    mov [SELECTED], al
    call redraw
    jmp describe

redraw:                             ; all pictures again
    push si
    sub si, si
.next:
    push word [HDLG]
    lea ax, [si + FIRST]
    push ax
    call control
    push ax
    push word 0
    push word 0
    push word 0
wincall w_clear
    inc si
    cmp si, 25
    jb .next
    pop si
    ret

; One skill: a line from the one above, its picture (behind a mesh while it is locked), its name, a box for every step.
; es:bx = the game window's DRAWITEMSTRUCT
%define DC    word [bp - 2]
%define LEFT_ word [bp - 4]
%define TOP_  word [bp - 6]
%define LOCKED byte [bp - 8]
%define OLD_PEN word [bp - 10]
%define OLD_BRUSH word [bp - 12]
%define PEN_  word [bp - 14]
draw_skill:
    push bp
    mov bp, sp
    sub sp, 30
    push si
    push di
    mov ax, [es:bx + 12]
    mov DC, ax
    mov ax, [es:bx + 14]
    mov LEFT_, ax
    mov ax, [es:bx + 16]
    mov TOP_, ax
    mov si, [es:bx + 2]
    sub si, FIRST
    mov ax, [es:bx + 8]
    test al, 0x10                   ; the keyboard has moved to it
    jz .stay
    test byte [es:bx + 6], 4
    jz .stay
    mov ax, si
    cmp al, [SELECTED]
    je .stay
    push word [HDLG]
    push word 0x111
    lea ax, [si + FIRST]
    push ax
    push word 0
    push word 0
wincall w_post
.stay:
    mov bx, si
    call price_of
    mov LOCKED, dl                  ; steps missing in its tree
    push DC                         ; pens and brushes the window came with
    push word 7                     ; black pen
    call stock
    push ax
    call pick
    mov OLD_PEN, ax
    push DC
    push word 0                     ; white brush
    call stock
    push ax
    call pick
    mov OLD_BRUSH, ax
    mov ax, LEFT_
    mov dx, TOP_
    mov cx, 124
    mov di, 50
    sub bx, bx
    call fill

    mov ax, si                      ; the line from above
    mov cl, 5
    div cl
    or ah, ah
    jz .no_line
    mov ax, LEFT_
    add ax, 17
    mov dx, TOP_
    mov cx, 2
    mov di, 11
    mov bx, 4                       ; black, or grey while locked
    cmp LOCKED, 0
    je .line
    mov bx, 2
.line:
    call fill
.no_line:
    push DC
    push word [INSTANCE]
    push word 0
    lea ax, [si + PICTURES]
    push ax
wincall w_load
    mov dx, LEFT_
    add dx, 2
    push dx
    mov dx, TOP_
    add dx, 13
    push dx
    push ax
wincall w_icon
    cmp LOCKED, 0
    je .open
    push DC                         ; the mesh
    push word 6
    call stock
    push ax
    call pick
    sub di, di
.mesh:
    mov ax, LEFT_
    add ax, 2
    mov dx, TOP_
    add dx, 13
    push ax
    push dx
    add ax, di
    call move
    pop dx
    pop ax
    push ax
    push dx
    add ax, 32
    add dx, 32
    sub dx, di
    call line
    pop dx
    pop ax
    push ax
    push dx
    add dx, di
    call move
    pop dx
    pop ax
    add ax, 32
    sub ax, di
    add dx, 32
    call line
    add di, 2
    cmp di, 32
    jb .mesh
    push DC
    push word 7
    call stock
    push ax
    call pick
.open:
    push DC                         ; the name, grey while locked
    sub ax, ax
    cmp LOCKED, 0
    je .ink
    mov ax, 0x8080
.ink:
    mov dx, ax
    sub dh, dh
    push dx
    push ax
wincall w_ink
    mov ax, LEFT_
    add ax, 40
    mov [bp - 22], ax
    add ax, 82
    mov [bp - 18], ax
    mov ax, TOP_
    add ax, 8
    mov [bp - 20], ax
    add ax, 32
    mov [bp - 16], ax
    push DC
    push cs
    mov bx, si
    shl bx, 1
    push word [cs:bx + skill_names]
    push word -1
    push ss
    lea ax, [bp - 22]
    push ax
    push word 0x10                  ; words go to the next line
wincall w_write
    mov al, [si + SKILLS]           ; the steps
    mov [bp - 24], al
    mov al, [cs:si + ranks]
    mov [bp - 23], al
    mov di, LEFT_
    add di, 40
.step:
    push DC
    push word 0
    cmp byte [bp - 24], 0
    jle .empty
    pop ax
    push word 4
.empty:
    call stock
    push ax
    call pick
    push DC
    push di
    mov ax, TOP_
    add ax, 41
    push ax
    add di, 9
    push di
    add ax, 7
    push ax
    call box
    add di, 3
    dec byte [bp - 24]
    dec byte [bp - 23]
    jnz .step

    mov ax, si                      ; the one looked at: the dotted frame of the game's own bags, in black
    cmp al, [SELECTED]
    jne .plain
    push word 2
    push word 1
    push word 0
    push word 0
wincall w_pen
    mov PEN_, ax
    push DC
    push ax
    call pick
    push DC
    push word 5
    call stock
    push ax
    call pick
    push DC
    mov ax, LEFT_
    push ax
    mov dx, TOP_
    add dx, 11
    push dx
    add ax, 37
    push ax
    add dx, 37
    push dx
    call box
.plain:
    push DC
    push OLD_BRUSH
    call pick
    push DC
    push OLD_PEN
    call pick
    mov ax, si
    cmp al, [SELECTED]
    jne .done
    push PEN_
wincall w_drop
.done:
    pop di
    pop si
    mov sp, bp
    pop bp
    ret

; small things that are needed more than once, since every call of the system may stand in one place only
pick:                               ; dc, object on the stack -> ax = the one before
    push bp
    mov bp, sp
    push word [bp + 6]
    push word [bp + 4]
wincall w_pick
    pop bp
    ret 4
stock:                              ; number on the stack -> ax
    push bp
    mov bp, sp
    push word [bp + 4]
wincall w_stock
    pop bp
    ret 2
fill:                               ; ax, dx = place, cx, di = size, bx = brush; inside draw_skill
    push ax
    push dx
    push cx
    push DC
    push bx
    call stock
    push ax
    call pick
    pop cx
    pop dx
    pop ax
    push DC
    push ax
    push dx
    push cx
    push di
    push word 0x00f0
    push word 0x0021
wincall w_fill
    ret
move:                               ; ax, dx; inside draw_skill
    push DC
    push ax
    push dx
wincall w_move
    ret
line:
    push DC
    push ax
    push dx
wincall w_line
    ret
control:                            ; window, number on the stack -> ax = its window
    push bp
    mov bp, sp
    push word [bp + 6]
    push word [bp + 4]
wincall w_get
    pop bp
    ret 4
box:                                ; dc, left, top, right, bottom on the stack
    push bp
    mov bp, sp
    push word [bp + 12]
    push word [bp + 10]
    push word [bp + 8]
    push word [bp + 6]
    push word [bp + 4]
wincall w_box
    pop bp
    ret 10

describe:                           ; everything about the hero and the selected skill
    mov bl, [CLASS]
    sub bh, bh
    shl bx, 1
    mov ax, [cs:bx + class_names]
    mov [ARGS], ax
    mov [ARGS + 2], cs
    mov ax, [LEVEL]
    mov [ARGS + 4], ax
    mov bx, YOU
    mov dx, you_format
    call print
    cmp byte [PAGE], 0
    je .skills
    push si
    mov al, [ATTR]
    sub ah, ah
    mov [ARGS], ax
    mov bx, ATTR_LINE
    mov dx, attr_format
    call print
    sub si, si
.attribute:
    mov al, [si + STATS]
    sub ah, ah
    mov [ARGS], ax
    mov dx, ax
    lea bx, [si + BARS]
    mov cx, 0x400
    call send
    lea bx, [si + VALUES]
    mov dx, raise_format
    call print
    sub cx, cx
    cmp byte [ATTR], 0
    je .fixed
    cmp byte [si + BASE], 100
    jge .fixed
    inc cx
.fixed:
    lea bx, [si + RAISE]
    call enable
    inc si
    cmp si, 4
    jb .attribute
    pop si
    ret
.skills:
    mov al, [POINTS]
    sub ah, ah
    mov [ARGS], ax
    mov bx, LEFT
    mov dx, left_format
    call print
    mov bl, [SELECTED]
    sub bh, bh
    shl bx, 1
    push bx
    mov ax, [cs:bx + skill_voices]
    mov bx, VOICE
    mov dx, cs
    call put
    pop bx
    mov ax, [cs:bx + skill_texts]
    mov bx, TELL
    mov dx, cs
    call put
    call price
    push ax
    push dx
    mov cx, max_format
    or ax, ax
    jz .price
    mov cx, need_format
    or dx, dx
    jnz .need
    mov cx, price_format
    cmp [POINTS], al
    jae .need
    mov cx, none_format
.need:
    mov [ARGS], dx
    mov al, [SELECTED]
    cbw
    mov bl, 5
    div bl
    cbw
    mov bx, ax
    shl bx, 1
    mov ax, [cs:bx + class_names + 2]
    mov [ARGS + 2], ax
    mov [ARGS + 4], cs
.price:
    mov dx, cx
    mov bx, PRICE
    call print
    pop dx
    pop ax
    sub cx, cx
    or dx, dx
    jnz .enable
    or ax, ax
    jz .enable
    cmp [POINTS], al
    jb .enable
    inc cx
.enable:
    mov bx, LEARN
    jmp enable

price:                              ; the selected skill -> ax = points for the next rank (0 = mastered), dx = ranks missing in its tree
    push bx
    push cx
    push si
    mov bl, [SELECTED]
    sub bh, bh
    jmp price_at
price_of:                           ; the same for skill bx; a mastered one is not locked
    push bx
    push cx
    push si
price_at:
    mov al, [bx + SKILLS]
    cmp al, [cs:bx + ranks]
    mov ax, 0
    mov dx, 0
    jae .out
    mov ax, bx
    mov cl, 5
    div cl                          ; al = tree, ah = place in it
    mov dl, al
    mov al, 5                       ; how much has been learned of this tree
    mul dl
    push ax
    sub ax, ax
    pop si
    mov dl, bl
    sub dh, dh
    sub dx, si                      ; place
    mov cx, 5
.count:
    add al, [si + SKILLS]
    inc si
    loop .count
    mov si, dx
    mov dl, [cs:si + needs]
    sub dh, dh
    sub dx, ax
    jns .missing
    sub dx, dx
.missing:
    mov ax, 1
.out:
    pop si
    pop cx
    pop bx
    ret
needs: db 0, 0, 0, 4, 7

learned:                            ; si = skill: what it changes at once
    mov dx, [LEVEL]
    or si, si
    jnz .not_weapon
    add word [TO_HIT], 5
    test byte [SKILLS + WEAPON_TRAINING], 1
    jz .not_weapon                  ; the second step is only for the eye
    inc word [TO_DAMAGE]
.not_weapon:
    cmp si, TOUGHNESS
    jne .not_tough
    shr dx, 1
    inc dx
    add [HP], dx
    add [HP + 2], dx
.not_tough:
    cmp si, ARMOR_MASTERY
    jne .not_armor
    add word [DEFENSE], 3
.not_armor:
    cmp si, QUICK_FEET
    jne .not_quick
    add word [SPEED], 5
.not_quick:
    cmp si, DEEP_MIND
    jne .not_deep
    shr dx, 1
    inc dx
    inc dx
    add [MANA], dx
    add [MANA + 2], dx
.not_deep:
    cmp si, STRONG_BACK
    jne .not_back
farcall capacity_call, CAPACITY
.not_back:
    cmp si, THRIFT
    jne .not_thrift
farcall shape_call, SPELL_COSTS
.not_thrift:
    ret

tree_format:  db '%s', 0
you_format:   db '%s, level %u', 0
raise_format: db '%u', 0
attr_format:  db 'Attribute points: %u', 0
left_format:  db 'Skill points: %u', 0
max_format:   db 'You have mastered this skill.', 0
need_format:  db 'First learn %u more in the %s skills.', 0
price_format: db 'The next step takes 1 skill point.', 0
none_format:  db 'You get a skill point at every new level.', 0

ranks: db 3, 3, 3, 2, 1,  3, 3, 3, 2, 1,  3, 3, 3, 2, 1,  3, 3, 3, 2, 1,  3, 3, 3, 2, 1
%macro skill 3
%%name: db %1, 0
%%text: db %2, 0
%%voice: db %3, 0
%assign COUNT COUNT + 1
%xdefine NAME_%[COUNT] %%name
%xdefine TEXT_%[COUNT] %%text
%xdefine VOICE_%[COUNT] %%voice
%endmacro
%assign COUNT 0
skill 'Weapon Training', 'Each step: blows and arrows hit 5% more often. Steps 1 and 3: blows do 1 more damage.', "The blade begins to follow your eye."
skill 'Toughness', 'Each step: 1 more hit point, and 1 more for every 2 levels, past and future.', "You have been knocked down before. You get up faster now."
skill 'Armor Mastery', 'Each step: 3 more armor value, whatever you wear.', "You wear your armor as if you were born in it."
skill 'Heavy Blow', 'Each step: 6% of your blows do double damage.', "There is a moment to put your whole weight behind the swing."
skill 'Second Strike', '10% of the time you strike a second time when a blow hits.', "Before the first blow has landed, the next is on its way."
skill 'Quick Feet', 'Each step: everything you do on foot is 5% faster.', "Your feet know the ground before you do."
skill 'Sharp Senses', 'Each step: 10% to notice each trap and secret door you pass. Searching works 10% better.', "A loose stone, a draft of cold air; the dungeon gives itself away."
skill 'Treasure Hunter', 'Each step: you find 20% more coins in the dungeon.', "Gold has a way of finding those who look for it."
skill 'Backstab', 'Each step: blows do 50% more damage to monsters that have not noticed you.', "What does not see you cannot parry."
skill 'Evasion', '15% of the blows that would hit you miss.', "You were standing there a moment ago."
skill 'Marksman', 'Each step: arrows hit 10% more often and do 2 more damage.', "You breathe out, and let go."
skill 'Arrow Saver', 'Each step: 15% of your arrows can be used again.', "A good arrow serves more than once."
skill 'Strong Back', 'Each step: you can carry 5 kilograms more.', "The pack is heavy, but the road is long."
skill 'Quick Shot', 'Each step: shooting takes 10% less time.', "Draw, loose, draw again."
skill 'Double Shot', '25% of the time a second arrow follows the first.', "The second shaft flies in the shadow of the first."
skill 'Deep Mind', 'Each step: 2 more mana, and 1 more for every 2 levels, past and future.', "Your thoughts run deep, and the well does not run dry."
skill 'Thrift', 'Each step: every spell costs 1 mana less, but never less than half.', "A quiet word does as much as a loud one."
skill 'Spell Power', 'Each step: your attack spells do 20% more damage.', "You no longer ask the fire. You command it."
skill 'Meditation', 'Each step: your mana comes back 50% faster.', "In the stillness between battles your strength returns."
skill 'Arcane Mastery', '15% of your spells cost no mana at all.', "The runes answer before you have finished speaking them."
skill 'Healing Hands', 'Each step: spells and potions heal you 10% better.', "Under your hands flesh remembers how it was."
skill 'Vigor', 'Each step: your wounds close 25% faster by themselves.', "Your wounds close as you walk."
skill 'Fortitude', 'Each step: everything that hurts you does 5% less damage.', "You have learned to bear what would break others."
skill 'Turn Undead', 'Each step: you do 25% more damage to the undead, with anything.', "The dead ought to rest. You remind them of it."
skill 'Divine Grace', 'Once on every level, a blow that would kill you leaves you alive with some hit points.', "The gods have not finished with you yet."
skill_names:
%assign I 1
%rep 25
    dw NAME_%[I]
%assign I I + 1
%endrep
skill_voices:
%assign I 1
%rep 25
    dw VOICE_%[I]
%assign I I + 1
%endrep
skill_texts:
%assign I 1
%rep 25
    dw TEXT_%[I]
%assign I I + 1
%endrep
db 'Classes 1', 0
%endif

%macro core 2                       ; name, entry: a call into the shared rules
    farcall %1, %2
%endmacro

%ifdef PIECE_LEVELS ; ---------------------------------------------- levels and time
dw level, regen, mana
dw ..@a, ..@b, ..@c
level:
core a, E_LEVEL
    jmp LEVEL_RETURN
regen:
core b, E_REGEN
    jmp REGEN_RETURN
mana:
core c, E_MANA
    jmp MANA_RETURN
%endif

%ifdef PIECE_SPELLS ; ---------------------------------------------- casting
dw cost, thrift, power
dw ..@a, ..@b, ..@c
cost:
    cbw
core a, E_COST
    mov di, ax
    jmp COST_RETURN
thrift:
core b, E_THRIFT
    add si, 12
    jmp THRIFT_RETURN
power:
core c, E_POWER
    mov cl, 6
    mov si, [bp + 8]
    jmp POWER_RETURN
%endif

%ifdef PIECE_COMBAT ; ---------------------------------------------- the hero's blows, and searching
dw noticed, second, blow, turn, find_chance
dw auto_search
dw ..@a, ..@b, ..@c, ..@d
noticed:                            ; before the blow lands: has the monster noticed the hero?
    mov al, [si + 0x0a]
    and ax, 0x80
    mov byte [SNEAK], 0
    jnz .yes
    inc byte [SNEAK]
.yes:
    jmp NOTICED_RETURN
second:                             ; di = the monster's place in the list
    push di
    push cs
    call MELEE
    mov bx, [di]
    or bx, bx
    jz .done
    mov bx, [bx]
    or bx, bx
    jz .done                        ; it died
    mov bx, [bx]
    cmp word [bx + 2], 0
    jle .done
core a, E_SECOND
    or ax, ax
    jz .done
    push di
    push cs
    call MELEE
.done:
    jmp SECOND_RETURN
blow:
core b, E_BLOW
    push word [bp + 6]
    push di
    sub ax, ax
    jmp BLOW_RETURN
turn:
    mov si, ax
core c, E_TURN
    push si
    push di
    jmp TURN_RETURN
find_chance:
core d, E_CHANCE
    mov [bp - 0x10], ax
    or di, di
    jmp FIND_RETURN
auto_search:                        ; the game's own search, without the time it takes
    enter_far 0x18
    mov word [bp - 0x14], 0
    jmp SEARCH
%endif

%ifdef PIECE_MONSTERS ; -------------------------------------------- blows at the hero
dw hurt, evade
dw ..@a, ..@b
hurt:
core a, E_HURT
    jmp HURT_RETURN
evade:
core b, E_EVADE
    or ax, ax
    jnz .miss
    mov si, [bp + 8]
    mov ax, 1000
    jmp EVADE_RETURN
.miss:
    sub ax, ax
    jmp EVADED
%endif

%ifdef PIECE_EFFECTS ; --------------------------------------------- healing and carrying
dw heal, carry
dw ..@a, ..@b
heal:
core a, E_HEAL
    mov ax, si
    add ax, [HP]
    jmp HEAL_RETURN
carry:
core b, E_CARRY
    mov ax, [bp - 6]
    mov dx, [bp - 4]
    jmp CARRY_RETURN
%endif

%ifdef PIECE_ITEMS ; ----------------------------------------------- coins in the dungeon
dw coins
dw ..@a
coins:
    sub ax, 100
    neg ax
core a, E_COINS
    jmp COINS_RETURN
%endif

%ifdef PIECE_STEP ; ------------------------------------------------ after a step
dw step
dw ..@a
step:
core a, E_STEP
    sub ax, ax
    mov [bp - 0x0a], ax
    jmp STEP_RETURN
%endif

%ifdef PIECE_NEW ; ------------------------------------------------- a new hero
dw new
%if PART = 1
dw weapon
%endif
dw ..@a
new:
core a, E_NEW
    jmp NEW_RETURN
%if PART = 1
weapon:                             ; instead of the dagger
    mov bl, [CHOSEN]
    sub bh, bh
    cmp bl, 5
    jbe .known
    mov bl, 0
.known:
    mov al, [cs:bx + .types]
    sub ah, ah
    jmp WEAPON_RETURN
.types: db 2, 7, 2, 2, 2, 8
%endif
%endif

%ifdef PIECE_LOADED ; ---------------------------------------------- after loading
dw loaded
dw ..@a
loaded:
core a, E_LOADED
    jmp LOADED_RETURN
%endif

%ifdef PIECE_CREATE ; ---------------------------------------------- the Character Creation dialog
dw filled, command
dw ..@a, ..@b
filled:
    mov word [DIFFICULTY], 1
    push word [bp + 0x0e]
core a, E_CREATE
    jmp FILLED_RETURN
command:
    mov di, [bp + 0x0a]
    cmp di, 0x120
    je .class
    mov ax, di
    jmp COMMAND_RETURN
.class:
    push word [bp + 0x0e]
    push word [bp + 8]
core b, E_PICK
    jmp COMMAND_DONE
%endif

%ifdef PIECE_LOOK_NEW ; -------------------------------------------- pictures of the hero
dw look
dw ..@a
look:
core a, E_LOOK_NEW
    ret
%endif

%ifdef PIECE_LOOK
dw look
dw ..@a
look:
core a, E_LOOK
    ret
%endif

%ifdef PIECE_KEYS ; ------------------------------------------------ the A key
dw command, key
dw ..@a
COMMAND equ 0x5c
command:
    cmp si, COMMAND
    jne .no
core a, E_SKILLS
.no:
    jmp NEXT_COMMAND
key:
    mov ax, COMMAND
    jmp KEY_DONE
%endif

%ifdef PIECE_MENU ; ------------------------------------------------ the menu: si = command
dw menu
menu:
    cmp byte [PLAYING], 1
    jne .no
    mov ax, 0x5c
    cmp si, MENU_SKILLS
    je .go
    dec ax
    cmp si, MENU_SHOOT
    je .go
.no:
    jmp MENU_NONE
.go:
    jmp MENU_COMMAND
%endif

%ifdef PIECE_ARROWS ; ---------------------------------------------- the hooks of Bows
dw time, after, spend, aim, aimed
dw ..@a, ..@b, ..@c, ..@d, ..@e
time:
core a, E_TIME
    jmp TIME_RETURN
after:                              ; bx = the bow, the target in [bp-4] and [bp-6]
    push bx
    mov ax, [bp - 4]
    mov dx, [bp - 6]
    call FIND
    pop cx
    jz .done
    push cx
core b, E_DOUBLE
    pop cx
    or ax, ax
    jz .done
    push cx
    push word [bp - 4]
    push word [bp - 6]
    push cs
    call SHOOT
.done:
    jmp AFTER_RETURN
spend:
core c, E_SAVE
    or ax, ax
    jnz .kept
    sub word [bx + 0x0e], 4
.kept:
    jmp SPEND_RETURN
aim:
core d, E_AIM
    add [TO_HIT], ax
    jmp AIM_RETURN
aimed:
    push ax
core e, E_AIM
    sub [TO_HIT], ax
    pop ax
    jmp AIMED_RETURN
%endif
