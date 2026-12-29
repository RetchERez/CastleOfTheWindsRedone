; More Spells: seven new spells, inside the segment that holds the game's own.
BITS 16
CPU 286
org ORIGIN

dw cast, aimed
dw ..@timer_call, ..@effect_call_a, ..@effect_call_b, ..@effect_call_c
dw ..@sight_call, ..@message_call

DRAIN_LIFE  equ 21
RESTORATION equ 22
THUNDERCLAP equ 36
HASTE       equ 37
SLUMBER     equ 38
MAGIC_MAP   equ 39
SPEED       equ 0x3c                ; the game's own effect numbers
HEAL        equ 0x64
HASTE_BONUS equ 50

%macro farcall 2                    ; name of the selector, offset
    db 0x9a
    dw %2
..@%1: dw 0xffff                    ; does not end the scope of the local labels
%endmacro

%macro enter_far 1                  ; the frame every routine of the game uses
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

cast:                               ; in the frame of the game's spell routine; di is not saved there
    mov si, [bp + 8]
    cmp si, DRAIN_LIFE
    je .aim
    push di
    cmp si, RESTORATION
    je .restoration
    cmp si, THUNDERCLAP
    je .thunderclap
    cmp si, HASTE
    je .haste
    cmp si, SLUMBER
    je .slumber
    cmp si, MAGIC_MAP
    je .map
    pop di
    mov ax, si
    jmp CAST_RETURN
.aim:
    jmp CAST_AIMED
.restoration:
    call restoration
    jmp .done
.thunderclap:
    call thunderclap
    jmp .done
.haste:
    mov ax, [bp + 6]                ; 1 when the hero casts it
    call haste
    jmp .done
.slumber:
    call slumber
    jmp .done
.map:
    call magic_map
.done:
    pop di
    mov si, [bp + 8]
    jmp CAST_DONE

aimed:                              ; after the target click: row [bp-4], column [bp-6]
    mov ax, [PENDING]
    cmp ax, DRAIN_LIFE
    je .drain
    jmp AIMED_RETURN
.drain:
    push word [bp - 4]
    push word [bp - 6]
    push cs
    call drain_life
    jmp AIMED_DONE

nothing_happens:
    mov ax, 316
message:                            ; text number in ax
    push ax
    push word 1
farcall message_call, MESSAGE
    ret

; row in ax, column in dx -> bx = the monster's table entry, zero flag set when nobody is there
find:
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

; the game's attack routine without flight and splash: type, row, column on the stack,
; damage in cx, element in dx, name in bx
strike:
    enter_far 0x116
    mov [bp - 0x0a], cx
    mov word [bp - 0x10], 0
    mov [bp - 0x0c], dx
    mov di, bx
    jmp ATTACK_HIT

; the game's sleep routine without the flight: row, column on the stack
drowse:
    enter_far 0xd2
    jmp SLEEP_HIT

drain_life:                         ; row, column on the stack
    enter_far 8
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
    push word 0
    push cs
    call SHOW_FLIGHT
    sub di, di
    mov ax, [bp + 8]
    mov dx, [bp + 6]
    call find
    jz .strike
    mov di, bx
    mov bx, [bx]
    mov bx, [bx]
    mov bx, [bx]
    mov ax, [bx + 2]
    mov [bp - 6], ax                ; its hit points before
.strike:
    push word 1
    push word [bp + 8]
    push word [bp + 6]
    mov cx, DRAIN_DAMAGE
    mov dx, 5                       ; the element undead and constructs are immune to
    mov bx, NAME_DRAIN
    push cs
    call strike
    or di, di
    jz .done
    mov ax, [bp - 6]
    mov bx, [di]
    mov bx, [bx]
    or bx, bx
    jz .taken                       ; it died: everything it had left
    mov bx, [bx]
    sub ax, [bx + 2]
.taken:
    cmp ax, 0
    jle .done
    inc ax
    shr ax, 1
    push word HEAL
    push word 0                     ; percent of all hit points
    push word 0
    push ax                         ; at least this many
    push word 0
    push word 1
farcall effect_call_a, EFFECT
.done:
    leave_far 4

thunderclap:                        ; everyone standing next to the hero
    push bp
    mov bp, sp
    sub sp, 2
    mov word [bp - 2], 0
    mov si, around
.next:
    mov al, [cs:si]
    cbw
    mov di, ax
    mov al, [ROW]
    sub ah, ah
    add di, ax
    mov al, [cs:si + 1]
    cbw
    mov dx, ax
    mov al, [COLUMN]
    sub ah, ah
    add dx, ax
    mov ax, di
    push dx
    call find
    pop dx
    jz .empty
    inc word [bp - 2]
    push word 2                     ; looks and sounds like lightning
    push di
    push dx
    mov cx, THUNDER_DAMAGE
    mov dx, 4
    mov bx, NAME_THUNDERCLAP
    push cs
    call strike
.empty:
    add si, 2
    cmp si, around + 16
    jb .next
    cmp word [bp - 2], 0
    jne .done
    call nothing_happens
.done:
    mov sp, bp
    pop bp
    ret
around: db -1,-1, -1,0, -1,1, 0,-1, 0,1, 1,-1, 1,0, 1,1

haste:                              ; ax = 1 when the hero casts it
    push ax
    cmp word [TIMER_NEXT], 0
    je .free
    cmp word [TIMER_NEXT + 2], SPEED
    je .already
    mov bx, [TIMER_LIST]
    or bx, bx
    jz .free
    mov bx, [bx]
    mov cx, [bx]
    jcxz .free
.scan:
    cmp word [bx + 6], SPEED
    je .already
    add bx, 10
    loop .scan
.free:
    push word SPEED
    push word HASTE_BONUS
    push word 0
    push word 0
    push word 0
    push word 1
farcall effect_call_b, EFFECT
    pop ax
    or ax, ax
    jz .time
    mov ax, [LEVEL]
.time:
    add ax, 10                      ; as long as the game's own Shield
    push word TIMER_NEXT
    push word TIMER_LIST
    push ax
    push word SPEED
    push word -HASTE_BONUS
    push word 0
    push word 0
farcall timer_call, 0
    ret
.already:
    pop ax
    jmp nothing_happens

restoration:                        ; the game's four "restore attribute" effects
    mov si, DRAINED
    sub di, di
.look:
    cmp byte [si], 0
    jge .fine
    inc di
.fine:
    inc si
    cmp si, DRAINED + 4
    jb .look
    or di, di
    jz .none
    mov si, 0x6e
.next:
    push si
    push word 1
    push word 0
    push word 0
    push word 0
    push word 1
farcall effect_call_c, EFFECT
    inc si
    cmp si, 0x71
    jbe .next
    ret
.none:
    jmp nothing_happens

slumber:                            ; everyone in sight, each with the game's own resistance check
    push bp
    mov bp, sp
    sub sp, 2
    mov word [bp - 2], 0
    mov si, MONSTERS + 2
.next:
    mov bx, [si]
    or bx, bx
    jz .skip
    mov bx, [bx]
    or bx, bx
    jz .skip
    mov bx, [bx]
    or bx, bx
    jz .skip
    mov bx, [bx]
    mov al, [bx + 0x16]
    sub ah, ah
    mov di, ax
    mov al, [bx + 0x17]
    push ax                         ; keep the column
    push di
    push ax
    mov al, [ROW]
    push ax
    mov al, [COLUMN]
    push ax
farcall sight_call, SIGHT
    pop dx
    or ax, ax
    jz .skip
    inc word [bp - 2]
    push di
    push dx
    push cs
    call drowse
.skip:
    add si, 2
    cmp si, MONSTERS + 512
    jb .next
    cmp word [bp - 2], 0
    jne .done
    call nothing_happens
.done:
    mov sp, bp
    pop bp
    ret

magic_map:
    push word 0
    push word 0
    push word [MAP_ROWS]
    push word [MAP_COLUMNS]
    push word 5                     ; walls and secret doors, but no traps
    push cs
    call REVEAL
    mov ax, 0x39c                   ; "You feel clairvoyant!"
    jmp message

db 'More Spells 1', 0
