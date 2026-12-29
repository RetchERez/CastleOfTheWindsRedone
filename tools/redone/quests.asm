; Side quests: new people in the towns, things to find, a Quest Log. One source, assembled for every segment (PIECE).
BITS 16
CPU 286
org ORIGIN

POINTS    equ STATE + 3             ; of Classes
ATTR      equ STATE + 0x1f
QUEST     equ STATE + 0x20          ; three bytes each: status (bits 0-1) and count, then row and column of the thing
DEEPEST   equ STATE + 0x58 + PART   ; deepest floor seen, for each part
KNOWN     equ STATE + 0x5b          ; how many people were waiting here the last time
SOUND     equ STATE + 0x88          ; read by Enhanced Audio
TALKING   equ STATE + 0x70          ; not saved: the quest talked about
QDLG      equ STATE + 0x72
MODE      equ STATE + 0x74          ; 0 = somebody talks, 1 = the log

NONE   equ 0
ACTIVE equ 1
READY  equ 2
DONE   equ 3
LOST   equ 0xff                     ; done, with a count no quest has

struc q                             ; as quest_table.py writes it
.title:  resw 1
.who:    resw 1
.ask:    resw 1
.wait:   resw 1
.ready:  resw 1
.after:  resw 1
.log:    resw 1
.reward: resw 1
.thing:  resw 1
.person: resw 1
.icon:   resw 1
.prey:   resw 1
.money:  resw 1
.part:   resb 1
.town:   resb 1
.row:    resb 1
.column: resb 1
.floors: resb 3
.need:   resb 1
.skill:  resb 1
.attr:   resb 1
.kind:   resb 1
.type:   resb 1
.magic:  resb 1
.heal:   resb 1
.opens:  resb 1
endstruc

FACE   equ 0x270
NAME_  equ 0x271
WORDS  equ 0x272
PRICE  equ 0x273
YES    equ 0x274
LIST   equ 0x280
TASK   equ 0x281
STAND  equ 0x282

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
%macro tell 1                       ; bx = text for %, ax = number for #
    mov si, %1
    call say
%endmacro

%ifdef PIECE_CORE ; ------------------------------------------------ in the segment of walking and fighting
dw h_walk, h_walked, h_kill
dw e_draw, e_look, e_log
dw ..@make_call, ..@insert_call, ..@destroy_call, ..@change_call, ..@update_a, ..@update_b
dw ..@print_call, ..@rand_call, ..@release_call, ..@redraw_call, ..@proc_segment
dw ..@w_make, ..@w_free, ..@w_dialog, ..@w_end, ..@w_send, ..@w_item, ..@w_show, ..@w_load, ..@w_icon

; ---- walking: si = the square, [bp-0xa] and [bp-0xc] its row and column
h_walk:
    pusha
    push es
    call tick
    mov ax, [bp - 0x0a]
    mov dx, [bp - 0x0c]
    call monster_there
    jc .no
    call person_at
    jnc .no
    mov [TALKING], bx
    mov word [RUN], 0
    cmp word [MOUSE], 1
    jne .talk
farcall release_call, RELEASE
.talk:
    call talk
    pop es
    popa
    jmp WALK_END
.no:
    pop es
    popa
    cmp byte [si + 2], 0
    jne .thing
    jmp WALK_FREE
.thing:
    jmp WALK_OBJECT

h_walked:                           ; the hero stands on the square now
    pusha
    push es
    call pick_up
    pop es
    popa
    test byte [si + 1], 1
    jz .no
    jmp WALKED_EVENT
.no:
    jmp WALKED_PLAIN

h_kill:                             ; si = the monster, [bp+8] = the hero did it
    cmp word [bp + 8], 0
    jne .hero
    jmp KILL_OTHER
.hero:
    pusha
    push es
    call killed
    pop es
    popa
    jmp KILL_HERO

; ---- which quest: every one keeps its table line in bx and its state in di
first:
    mov bx, quests
    mov di, QUEST
    ret
next:                               ; carry clear after the last one
    add bx, q_size
    add di, 3
    cmp di, QUEST + 3 * QUESTS
    ret

here:                               ; carry when the person of quest bx stands on this floor
    cmp byte [cs:bx + q.part], PART
    jne .no
    mov cl, [cs:bx + q.town]
    cmp cl, [FLOOR]
    jne .no
    mov cl, [DEEPEST]
    cmp cl, [cs:bx + q.opens]
    jb .no
    stc
    ret
.no:
    clc
    ret

person_at:                          ; ax, dx = row, column -> carry and bx = the quest
    push di
    push cx
    call first
.next:
    cmp al, [cs:bx + q.row]
    jne .other
    cmp dl, [cs:bx + q.column]
    jne .other
    call here
    jc .out
.other:
    call next
    jb .next
    clc
.out:
    pop cx
    pop di
    ret

wanted:                             ; carry when the thing of quest bx, di lies on this floor
    cmp byte [cs:bx + q.part], PART
    jne .no
    cmp word [cs:bx + q.thing], 0
    je .no
    push ax
    push si
    mov al, [di]
    mov ah, al
    and ah, 3
    cmp ah, ACTIVE
    jne .not
    shr al, 2
    sub ah, ah
    mov si, ax
    mov al, [cs:bx + si + q.floors]
    cmp al, [FLOOR]
    jne .not
    pop si
    pop ax
    stc
    ret
.not:
    pop si
    pop ax
.no:
    clc
    ret

thing_at:                           ; ax, dx = row, column -> carry, bx and di = the quest
    call first
.next:
    cmp al, [di + 1]
    jne .other
    cmp dl, [di + 2]
    jne .other
    call wanted
    jc .out
.other:
    call next
    jb .next
    clc
.out:
    ret

square:                             ; ax, dx = row, column -> si
    mov si, ax
    shl si, 6
    add si, dx
    push si
    shl si, 1
    push bp
    mov bp, sp
    add si, [bp + 2]
    pop bp
    add sp, 2
    add si, MAP
    ret

monster_there:                      ; ax, dx = row, column -> carry
    push si
    push bx
    call square
    mov bl, [si + 2]
    sub bh, bh
    or bl, bl
    jz .no
    shl bx, 1
    mov bx, [bx + OBJECTS]
    or bx, bx
    jz .no
    mov bx, [bx]
    cmp word [bx], 0
    je .no
    stc
    jmp short .out
.no:
    clc
.out:
    pop bx
    pop si
    ret

; ---- before every step: depth, the burned hamlet, hidden things, new people
tick:
    pusha
    mov ax, [FLOOR]
%if PART = 1
    cmp ax, 21                      ; the burned hamlet
    ja .deep
    jne .not_burned
    jmp short .burned
.not_burned:
%endif
    cmp al, [DEEPEST]
    jbe .deep
    mov [DEEPEST], al
.deep:
%if PART = 1
    cmp ax, 7
    jb .no_fire
.burned:
    mov di, QUEST
.lost:
    mov al, [di]
    and al, 3
    jz .fine
    cmp al, DONE
    je .fine
    mov byte [di], LOST
.fine:
    add di, 3
    cmp di, QUEST + 3 * HAMLET
    jb .lost
.no_fire:
%endif
    call first
    sub bp, bp                      ; people waiting here
.next:
    call here
    jnc .not_here
    inc bp
.not_here:
    call wanted
    jnc .other
    cmp word [di + 1], 0
    jne .other
    call hide
.other:
    call next
    jb .next
    mov ax, bp
    or ax, ax
    jz .out
    cmp al, [KNOWN]
    mov [KNOWN], al
    jbe .out
    tell s_new
.out:
    popa
    ret

hide:                               ; lay the thing of quest di on a square of a room, out of sight when possible
    pusha
    mov bp, 1500
.again:
    mov ax, [ROWS]
    call random
    mov cx, ax
    mov ax, [COLUMNS]
    call random
    mov dx, ax
    mov ax, cx
    call square
    cmp byte [si + 2], 0
    jne .other
    mov cl, [si + 1]
    test cl, 1
    jnz .other
    cmp bp, 700
    jb .seen_too
    test cl, 2
    jnz .other
.seen_too:
    cmp bp, 200
    jb .anywhere
    test cl, 0x20                   ; a room
    jz .other
.anywhere:
    mov cl, [si]
    and cl, 0xfe
    cmp cl, 0x12                    ; stairs
    je .other
    cmp al, [HERO_ROW]
    jne .free
    cmp dl, [HERO_ROW + 1]
    je .other
.free:
    push ax
    push dx
    push si
    push cs
    call WALKABLE
    pop dx
    pop cx
    or ax, ax
    jz .other
    mov [di + 1], cl
    mov [di + 2], dl
    test byte [si + 1], 2
    jz .out
    push cx                         ; it lies in plain sight
    push dx
    push word 1
farcall redraw_call, REDRAW
    jmp short .out
.other:
    dec bp
    jnz .again
.out:
    popa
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

pick_up:
    call standing
    call thing_at
    jnc .out
    mov word [RUN], 0
    push bx
    mov bx, [cs:bx + q.thing]
    tell s_found
    pop bx
    call one_more
.out:
    ret

standing:                           ; ax, dx = where the hero is
    mov al, [HERO_ROW]
    sub ah, ah
    mov dl, [HERO_ROW + 1]
    sub dh, dh
    ret

one_more:                           ; quest bx, di has come one further
    mov word [di + 1], 0
    add byte [di], 4
    mov al, [di]
    shr al, 2
    cmp al, [cs:bx + q.need]
    jae .ready
    ret
.ready:
    mov byte [di], READY
    push bx
    mov bx, [cs:bx + q.who]
    tell s_return
    pop bx
    ret

killed:                             ; si = the monster
    mov dx, [si]                    ; its group and kind
    call first
.next:
    cmp byte [cs:bx + q.part], PART
    jne .other
    mov al, [di]
    and al, 3
    cmp al, ACTIVE
    jne .other
    mov si, [cs:bx + q.prey]
    or si, si
    jz .other
.look:
    mov ax, [cs:si]
    add si, 2
    cmp al, 0xff
    je .other
    or al, al
    jz .group
    cmp ah, dh
    jne .look
    jmp short .hit
.group:
    cmp ah, dl
    jne .look
.hit:
    push dx
    call one_more
    pop dx
.other:
    call next
    jb .next
    ret

; ---- drawing: ax = square, cx = window, dx and bx = place
e_draw:
    mov di, ax
    test byte [di + 1], 2
    jz .out
    mov bp, bx
    push dx
    sub ax, MAP
    sub dx, dx
    mov si, 3
    div si
    mov dx, ax
    shr ax, 6
    and dx, 63
    call monster_there
    jc .drop
    push ax
    mov si, ax
    call person_at
    mov ax, si
    jnc .things
    pop ax
    push word [cs:bx + q.person]
    jmp short .show
.things:
    pop ax
    cmp al, [HERO_ROW]
    jne .look
    cmp dl, [HERO_ROW + 1]
    je .drop
.look:
    call thing_at
    jnc .drop
    push word [cs:bx + q.icon]
.show:
    pop ax
    pop dx
    call picture
    retf
.drop:
    pop dx
.out:
    retf

picture:                            ; ax = icon, cx = window, dx and bp = place
    push cx
    push dx
    push bp
    push word [INSTANCE]
    push word 0
    push ax
wincall w_load
    push ax
wincall w_icon
    ret

; ---- looking: ax, dx = row, column -> carry when told
e_look:
    call person_at
    jc .person
    call thing_at
    jnc .out
    mov bx, [cs:bx + q.thing]
    jmp short .tell
.person:
    mov bx, [cs:bx + q.who]
.tell:
    tell s_see
    stc
.out:
    retf

; ---- one line below the map: si = text, % = the text bx, # and $ = the numbers ax and dx
say:
    pusha
    push es
    push ds
    pop es
    sub sp, 200
    mov di, sp
    call fill
    mov ax, sp
    push ax
    push word 0
farcall print_call, PRINT
    add sp, 200
    pop es
    popa
    ret

fill:                               ; ss:di gets the line
    cld
.next:
    mov cl, [cs:si]
    inc si
    cmp cl, '%'
    je .text
    cmp cl, '#'
    je .number
    cmp cl, '$'
    je .second
    mov [di], cl
    inc di
    or cl, cl
    jnz .next
    ret
.text:
    push si
    mov si, bx
.copy:
    mov cl, [cs:si]
    inc si
    or cl, cl
    jz .copied
    mov [di], cl
    inc di
    jmp .copy
.copied:
    pop si
    jmp .next
.second:
    push ax
    mov ax, dx
    jmp short .digits
.number:
    push ax
.digits:
    aam
    or ah, ah
    jz .single
    add ah, '0'
    mov [di], ah
    inc di
.single:
    add al, '0'
    mov [di], al
    inc di
    pop ax
    jmp .next

; ---- the two windows
talk:                               ; TALKING = the quest
    call state_of
    mov al, [di]
    and al, 3
    push ax
    mov byte [MODE], 0
    call window
    pop dx
    cmp ax, 1
    jne .out
    or dl, dl
    jz .taken
    cmp dl, READY
    jne .out
    call pay
    jc .out
    mov byte [SOUND + 3], 7
    mov byte [MODE], 0
    call window                     ; the thanks
    jmp short .out
.taken:
    call state_of
    mov byte [di], ACTIVE
    mov word [di + 1], 0
    mov bx, [cs:bx + q.title]
    tell s_taken
    mov byte [SOUND + 3], 6
.out:
    push word 0
farcall update_a, UPDATE
    push word 1
farcall update_b, UPDATE
    ret

state_of:                           ; the quest talked about -> bx, di
    mov ax, [TALKING]
    mov bx, ax
    sub ax, quests
    sub dx, dx
    mov cx, q_size
    div cx
    mov di, ax
    shl di, 1
    add di, ax
    add di, QUEST
    ret

window:                             ; -> ax = the button
    push bp
    mov bp, sp
    sub sp, 6
    db 0xb8                         ; mov ax, segment of the dialog procedure
..@proc_segment: dw 0xffff
    push ax
    push word dialog
    push word [INSTANCE]
wincall w_make
    mov [bp - 4], ax
    mov [bp - 2], dx
    or ax, dx
    jz .out
    push word [INSTANCE]
    push word 0
    mov al, [MODE]
    sub ah, ah
    add ax, DIALOG
    push ax
    push word [WINDOW]
    push word [bp - 2]
    push word [bp - 4]
wincall w_dialog
    mov [bp - 6], ax
    push word [bp - 2]
    push word [bp - 4]
wincall w_free
    mov ax, [bp - 6]
.out:
    leave
    ret

e_log:
    enter_far 2
    mov byte [MODE], 1
    call window
    leave_far 0

dialog:                             ; ax = our data segment, from the instance thunk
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
    les bx, [bp + 6]                ; the face
    mov cx, [es:bx + 12]
    mov dx, [es:bx + 14]
    mov si, [es:bx + 16]
    mov bx, [TALKING]
    mov ax, [cs:bx + q.person]
    push bp
    mov bp, si
    call picture
    pop bp
    jmp short .yes
.no:
    sub ax, ax
    jmp short .out
.init:
    mov ax, [bp + 0x0e]
    mov [QDLG], ax
    cmp byte [MODE], 0
    jne .list
    call speak
    jmp short .yes
.list:
    call show_list
    jmp short .yes
.command:
    mov ax, [bp + 0x0a]
    cmp ax, 2
    je .close
    cmp ax, YES
    je .agree
    cmp ax, 1
    je .close
    cmp ax, LIST
    jne .no
    cmp word [bp + 8], 1            ; another line of the log
    jne .no
    call show_quest
    jmp short .yes
.agree:
    mov ax, 1
    jmp short .end
.close:
    sub ax, ax
.end:
    push word [bp + 0x0e]
    push ax
wincall w_end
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

put:                                ; cx = control, dx = text of ours
    pusha
    push es
    push cx
    push word 0x0c                  ; WM_SETTEXT
    push word 0
    push cs
    push dx
    call send
    pop es
    popa
    ret

put_line:                           ; cx = control, si, bx, ax, dx as for a line
    pusha
    push es
    push ds
    pop es
    push cx
    sub sp, 200
    mov di, sp
    call fill
    mov di, sp
    push word [di + 200]
    push word 0x0c
    push word 0
    push ss
    push di
    call send
    add sp, 202
    pop es
    popa
    ret

send:                               ; control, message, word and long, as pushed -> ax
    push bp
    mov bp, sp
    push word [QDLG]
    push word [bp + 12]
    push word [bp + 10]
    push word [bp + 8]
    push word [bp + 6]
    push word [bp + 4]
wincall w_send
    pop bp
    ret 10

speak:
    call state_of
    mov si, di
    mov cx, NAME_
    mov dx, [cs:bx + q.who]
    call put
    mov al, [si]
    mov ah, al
    shr al, 2
    and ah, 3
    mov cx, WORDS
    cmp ah, ACTIVE
    je .active
    cmp ah, READY
    je .ready
    cmp ah, DONE
    je .done
    mov dx, [cs:bx + q.ask]
    call remember
    call put
    mov cx, YES
    mov dx, s_help
    call put
    mov cx, 2
    mov dx, s_later
    call put
.offer:
    push bx
    mov bx, [cs:bx + q.reward]
    mov cx, PRICE
    mov si, s_reward
    call put_line
    pop bx
    ret
.ready:
    mov dx, [cs:bx + q.ready]
    call put
    mov cx, YES
    mov dx, s_give
    cmp word [cs:bx + q.thing], 0
    jne .button
    mov dx, s_did
.button:
    call put
    mov cx, 2
    mov dx, s_later
    call put
    jmp .offer
.active:
    mov dx, [cs:bx + q.wait]
    call put
    mov cl, [cs:bx + q.need]
    cmp cl, 1
    je .alone                       ; one thing to find: nothing to count
    call progress
.alone:
    jmp short .leave
.done:
    mov dx, [cs:bx + q.after]
    call put
.leave:
    push word [QDLG]
    push word YES
wincall w_item
    push ax
    push word 0
wincall w_show
    mov cx, 2
    mov dx, s_bye
    jmp put

remember:                           ; dx = what somebody says when they know you
%if PART = 2
    push ax
    push cx
    push bx
    sub bx, quests
    mov ax, bx
    push dx
    sub dx, dx
    mov cx, q_size
    div cx
    pop dx
    cmp al, [cs:remembered + 1]
    jne .no
    mov al, [cs:remembered]
    mov bl, 3
    mul bl
    mov bx, ax
    mov al, [bx + QUEST]
    cmp al, LOST
    je .no
    and al, 3
    cmp al, DONE
    jne .no
    mov dx, [cs:remembered + 2]
.no:
    pop bx
    pop cx
    pop ax
%endif
    ret

progress:                           ; quest bx, al = how many -> "So far: 3 of 8"
    sub ah, ah
    mov dl, [cs:bx + q.need]
    sub dh, dh
    mov cx, PRICE
    cmp byte [MODE], 0
    je .control
    mov cx, STAND
.control:
    mov si, s_count
    jmp put_line

; ---- the Quest Log
show_list:
    call first
    sub si, si
.next:
    test byte [di], 3
    jz .other
    inc si
    push si
    push di
    push bx
    push word LIST
    push word 0x401                 ; one more line
    push word 0
    push cs
    push word [cs:bx + q.title]
    call send
    pop bx
    pop di
    pop si
.other:
    call next
    jb .next
    or si, si
    jnz .some
    mov cx, TASK
    mov dx, s_empty
    jmp put
.some:
    push word LIST
    push word 0x407                 ; look at the first one
    push word 0
    push word 0
    push word 0
    call send
show_quest:
    push word LIST
    push word 0x409                 ; which line
    push word 0
    push word 0
    push word 0
    call send
    or ax, ax
    js .out
    mov cx, ax
    call first
.next:
    test byte [di], 3
    jz .other
    dec cx
    js .this
.other:
    call next
    jb .next
.out:
    ret
.this:
    mov cx, TASK
    mov dx, [cs:bx + q.log]
    call put
    mov al, [di]
    cmp al, LOST
    je .lost
    mov ah, al
    shr al, 2
    and ah, 3
    cmp ah, DONE
    je .done
    cmp ah, READY
    je .ready
    cmp byte [cs:bx + q.part], PART
    jne .left
    cmp byte [cs:bx + q.need], 1
    je .search
    jmp progress
.search:
    mov dx, s_search
    jmp short .plain
.lost:
    mov dx, s_lost
    jmp short .plain
.left:
    mov dx, s_left
.plain:
    mov cx, STAND
    jmp put
.done:
    mov si, s_done
    mov bx, [cs:bx + q.reward]
    jmp short .line
.ready:
    cmp byte [cs:bx + q.part], PART
    jne .left
    mov si, s_return
    mov bx, [cs:bx + q.who]
.line:
    mov cx, STAND
    jmp put_line

; ---- the reward: carry when the pack has no room, and then nothing is given
pay:
    call state_of
    push bx
    push di
    mov cl, [cs:bx + q.kind]
    or cl, cl
    jnz .item
    jmp .given
.item:
    mov di, 400                     ; tries for an enchanted one
.make:
    push bx
    push word 10
    sub ah, ah
    mov al, [cs:bx + q.kind]
    push ax
    mov al, [cs:bx + q.type]
    push ax
    mov al, 1
    sub al, [cs:bx + q.magic]
    push ax
farcall make_call, MAKER
    pop bx
    or ax, ax
    jnz .made
    jmp .full
.made:
    mov si, ax
    push bx
    mov bx, [si]
    mov al, [bx + 9]
    or byte [bx + 9], 1             ; and you know what it is
    pop bx
    cmp byte [cs:bx + q.magic], 0
    je .good
    and al, 6
    cmp al, 2
    je .good
    dec di
    jz .good
    push si
    call destroy
    jmp .make
.good:
    push bx
    mov bx, [HERO]
    mov bx, [bx]
    mov ax, [bx + 0x6c]
    pop bx
    or ax, ax
    jz .no_room
    push bx
    push si
    push ax
    push word -1
    push word 1
farcall insert_call, INSERT
    pop bx
    or ax, ax
    jnz .given
.no_room:
    push si
    call destroy
.full:
    pop di
    pop bx
    tell s_full
    stc
    ret
.given:
    pop di
    pop bx
    mov byte [di], DONE
    mov ax, [cs:bx + q.money]
    or ax, ax
    jz .no_money
    push bx
    push word 0
    push ax
farcall change_call, CHANGE
    pop bx
.no_money:
    mov al, [cs:bx + q.skill]
    add [POINTS], al
    mov al, [cs:bx + q.attr]
    add [ATTR], al
    cmp byte [cs:bx + q.heal], 0
    je .no_heal
    mov ax, [HP + 2]
    cmp [HP], ax
    jge .mana
    mov [HP], ax
.mana:
    mov ax, [HP + 6]
    cmp [HP + 4], ax
    jge .no_heal
    mov [HP + 4], ax
.no_heal:
    push bx
    mov bx, [cs:bx + q.reward]
    tell s_received
    pop bx
    mov al, [cs:bx + q.skill]
    or al, [cs:bx + q.attr]
    jz .out
    tell s_spend
.out:
    clc
    ret

destroy:                            ; the item
    pop ax
    pop dx
    push ax
    push bx
    push dx
farcall destroy_call, DESTROY
    pop bx
    ret

s_new:      db "Somebody in town looks as if they could use your help.", 0
s_see:      db "You see %.", 0
s_found:    db "You find %!", 0
s_return:   db "Return to % for your reward.", 0
s_taken:    db "New quest: %. Press Q for your Quest Log.", 0
s_received: db "You receive %.", 0
s_spend:    db "You have new points to spend! Press A for your skills.", 0
s_full:     db "Your pack cannot hold the reward. Make some room and come back.", 0
s_reward:   db "Reward: %", 0
s_count:    db "So far: # of $", 0
s_help:     db "I will &help", 0
s_later:    db "&Not now", 0
s_give:     db "&Hand it over", 0
s_did:      db "It is &done", 0
s_bye:      db "&Farewell", 0
s_search:   db "Not found yet.", 0
s_done:     db "Finished. You received %.", 0
s_lost:     db "The hamlet burned before you could finish this.", 0
s_left:     db "You moved on without finishing this.", 0
s_empty:    db "You have no quests yet. People in the towns may need your help: walk up to them to talk.", 0
%include QUEST_DATA
%endif

%ifdef PIECE_DRAW ; ------------------------------------------------ the end of drawing one square
dw draw
dw ..@core_draw
draw:
    test byte [bp + 0x0a], 2         ; only the ground is wanted
    jnz .no
    pusha
    push es
    mov ax, [bp + 0x0e]
    mov cx, [bp + 0x0c]
    mov dx, [bp + 8]
    mov bx, [bp + 6]
farcall core_draw, E_DRAW
    pop es
    popa
.no:
    pop si
    pop di
    dec bp
    jmp DRAW_RETURN
%endif

%ifdef PIECE_ROW ; ------------------------------------------------- the end of painting a row: plain ground is painted in one piece
dw row
dw ..@core_row
row:
    pusha
    push es
    mov di, [bp + 0x0a]
.next:
    cmp di, [bp + 8]
    jge .done
    mov si, [bp + 0x0c]
    mov bx, si
    sub bx, [TOP]
    shl bx, 5                       ; place on the window
    shl si, 6
    add si, di
    mov ax, si
    shl ax, 1
    add ax, si
    add ax, MAP
    mov si, ax
    cmp byte [si], 0x10             ; the others were drawn one by one
    jae .drawn
    cmp byte [si + 2], 0
    jne .drawn
    mov dx, di
    sub dx, [LEFT]
    shl dx, 5
    mov cx, [bp + 0x0e]
    push di
    push bp
farcall core_row, E_DRAW
    pop bp
    pop di
.drawn:
    inc di
    jmp .next
.done:
    pop es
    popa
    pop si
    pop di
    dec bp
    jmp ROW_RETURN
%endif

%ifdef PIECE_LOOK ; ------------------------------------------------ what lies on a square
dw look
dw ..@core_look
look:
    mov bx, [bp + LOOKED]
    test byte [bx + 1], 2
    jz .no
    cmp byte [bx + 2], 0
    jne .no
    pusha
    push es
    mov ax, [bp + 8]
    mov dx, [bp + 6]
farcall core_look, E_LOOK
    pop es
    popa
    jnc .no
    jmp LOOK_DONE
.no:
    mov bx, [bp + LOOKED]
    jmp LOOK_RETURN
%endif

%ifdef PIECE_KEYS ; ------------------------------------------------ the Q key
dw command, key
dw ..@core_log
COMMAND equ 0x5d
command:
    cmp si, COMMAND
    jne .no
farcall core_log, E_LOG
.no:
    jmp NEXT_COMMAND
key:
    mov ax, COMMAND
    jmp KEY_DONE
%endif

%ifdef PIECE_MENU ; ------------------------------------------------ the menu: si = command
dw menu
menu:
    cmp si, MENU_LOG
    jne .no
    cmp byte [PLAYING], 1
    jne .no
    mov ax, 0x5d
    jmp MENU_COMMAND
.no:
    jmp NEXT_MENU
%endif
