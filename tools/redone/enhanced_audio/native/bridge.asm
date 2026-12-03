bits 16
org ORIGIN

%define TITLE 1
%define ORIGINAL_BEEP 2
%define AUDIO_MESSAGE 0x8477
%define PATH_CAPACITY 260
%if CHAPTER == 1
    %define EQUIPMENT 0x4dea
    %define DRAGGED_ITEM 0x4d8c
    %define PLAYER_Y 0x4d1c
    %define FLOOR_OBJECT 0x0ce4
    %define OBJECT_HANDLES 0x4960
%else
    %define EQUIPMENT 0x4ef0
    %define DRAGGED_ITEM 0x4e92
    %define PLAYER_Y 0x4e22
    %define FLOOR_OBJECT 0x0cf4
    %define OBJECT_HANDLES 0x4a66
%endif

%macro user_call 2
    db 0x9a
%1: dw 0xffff, 0
%endmacro

%if MODE == 1
    dw title_hook
%elif MODE == 2
    dw beep_hook
%elif MODE == 4
    dw shutdown_hook, quit_relocation, module_relocation, free_relocation
%else
    dw event_hook
%endif
%if MODE != 4
    dw find_relocation, post_relocation
%endif
%if MODE == 2
    dw beep_relocation
%elif MODE == 1
    dw module_relocation, path_relocation, open_relocation, close_relocation, load_relocation
%endif

%if MODE == 1
title_hook:
    pushf
    pusha
    push ds
    push es
    push cs
    push word audio_module
    user_call module_relocation, 47
    test ax, ax
    jnz title_publish
    ; Build the full path beside the executable. A missing optional DLL
    ; should leave the original startup flow and beep behavior available.
    mov bp, sp
    sub sp, PATH_CAPACITY
    lea di, [bp - PATH_CAPACITY]
    push word [INSTANCE_HANDLE]
    push ss
    push di
    push word PATH_CAPACITY
    user_call path_relocation, 49
    cmp ax, PATH_CAPACITY
    jae title_restore_stack
    mov cx, ax
    jcxz title_restore_stack
    push ss
    pop es
    lea di, [bp - PATH_CAPACITY]
    add di, ax
title_find_directory:
    cmp byte [es:di - 1], 0x5c
    je title_append_dll
    dec di
    loop title_find_directory
    jmp title_restore_stack
title_append_dll:
    lea dx, [bp - (audio_dll_end - audio_dll)]
    cmp di, dx
    ja title_restore_stack
    push ds
    push cs
    pop ds
    mov si, audio_dll
    mov cx, audio_dll_end - audio_dll
    cld
    rep movsb
    pop ds
    lea di, [bp - PATH_CAPACITY]
    push ss
    push di
    push word 0
    user_call open_relocation, 85
    cmp ax, -1
    je title_restore_stack
    push ax
    user_call close_relocation, 81
    lea di, [bp - PATH_CAPACITY]
    push ss
    push di
    user_call load_relocation, 95
title_restore_stack:
    mov sp, bp
title_publish:
    mov bx, TITLE
    xor si, si
    call publish
    pop es
    pop ds
    popa
    popf
    push word [STARTUP_ARGUMENT]
    jmp TITLE_SITE + 4
%elif MODE == 2
beep_hook:
    push bp
    mov bp, sp
    pushf
    pusha
    push ds
    push es
    mov bx, ORIGINAL_BEEP
    mov si, [bp + 6]
    call publish
    test ax, ax
    jnz beep_matched
    pop es
    pop ds
    popa
    popf
    push word [bp + 6]
    user_call beep_relocation, 104
    pop bp
    retf 2
beep_matched:
    pop es
    pop ds
    popa
    popf
    pop bp
    retf 2
%elif MODE == 4
shutdown_hook:
    push bp
    mov bp, sp
    pushf
    pusha
    push ds
    push es
    push cs
    push word audio_module
    user_call module_relocation, 47
    test ax, ax
    jz shutdown_quit
    push ax
    user_call free_relocation, 96
shutdown_quit:
    pop es
    pop ds
    popa
    popf
    push word [bp + 6]
    user_call quit_relocation, 6
    pop bp
    retf 2
%else
event_hook:
    pushf
    pusha
    push ds
    push es
%if EVENT == 8 || EVENT == 12 || EVENT == 13
%if EVENT == 13
    ; The original game has formatted a player-facing attack message.
    ; This frame still holds the attacker, including on a narrated miss.
    test ax, ax
    jz .skip
    mov dx, si
    mov si, [bp + FIELD]
    test si, si
    jz .skip
    ; The native line names the attacking creature and the resolved action.
    ; The species is read only where that player-facing line is published.
    push si
    cmp dx, 0x3c4           ; "fires an arrow at"
    jne .check_poison
    mov si, 12
    jmp .attack_effect
.check_poison:
    cmp dx, 0x21a           ; "poisons"
    jne .creature
    mov si, 17
.attack_effect:
    mov bx, 14
    jmp .narrated
.creature:
    xor ax, ax
    mov al, [si + 1]
    mov si, ax
    mov bx, 16
.narrated:
    call publish
    pop si
%endif
%if EVENT == 8
    ; Here AX is committed damage, SI is its target, and native narration
    ; and player XP-credit flags are still on the caller's stack.
    test ax, ax
    jle .skip
    cmp word [bp + 8], 0
    je .skip
%endif
    cmp byte [si], 0x10
    jne .skip
    test byte [si + 0x1b], 2
    jz .skip
    mov cl, [si + 1]
    mov ax, [0x96]
%if CHAPTER == 1
    cmp cl, 0x4a
    jne .skip
    cmp ax, 20
    jne .skip
%else
    cmp cl, 0x83
    jne .king
    cmp ax, 27
    jne .skip
    jmp .boss
.king:
    mov dl, cl
    sub dl, 0x84
    cmp dl, 3
    ja .skip
    xor dh, dh
    shl dx, 1
    add dx, 18
    cmp ax, dx
    jne .skip
%endif
.boss:
%if EVENT == 8
    cmp word [bp + 6], 0
    je .defeat
%endif
    push si
    mov si, cx
    and si, 0xff
    mov bx, 8
    call publish
    pop si
%if EVENT == 8
.defeat:
    cmp word [si + 2], 0
    jg .skip
    xor ax, ax
    mov al, [si + 1]
    mov si, ax
    mov bx, 9
    call publish
%endif
    jmp .skip
%elif EVENT == 7
    mov si, [bp + 8]
    cmp si, 0x254             ; "You set off the trap!"
    je .send
    cmp si, 0x255             ; "You trigger a teleport trap!"
    je .send
    cmp si, 0x233             ; "You fall through a trap door!"
    je .send
    cmp si, 0x33e             ; "You see a door open!"
    je .send
    cmp si, 0x33f             ; "You see a door smashed open!"
    je .send
    cmp si, 0x205             ; "You don't have enough mana!"
    je .send
    cmp si, 0x224             ; "You are covered with acid!"
    je .send
    cmp si, 0x22e             ; "You are sprayed with acid!"
    je .send
    cmp si, 0x401             ; "The gate is too heavy to open."
    je .send
    cmp si, 0x3f7             ; "The gate is closed"
    je .send
    cmp si, 0x1d1             ; "You can't reach it!"
    je .send
    cmp si, 0x1d2             ; "Nothing there to open"
    je .send
    cmp si, 0x1d5             ; "Nothing there to close!"
    je .send
    cmp si, 0x1a
    jb .skip
    cmp si, 0x1b
    jbe .send
    cmp si, 0x1c
    je .skip
    cmp si, 0x1f
    jbe .send
    cmp si, 0x75
    jb .skip
    cmp si, 0x83
    jbe .send
    cmp si, 0xd3
    je .send
    cmp si, 0xd5
    jne .skip
%elif EVENT == 10
    cmp word [FIELD], 0
    jg .skip
    xor si, si
%elif EVENT == 11
    xor si, si
%elif EVENT == 14
    mov si, FIELD
%elif EVENT == 15
    ; The native melee roll has returned and the equipped weapon still exists.
    mov bx, [EQUIPMENT]
    mov bx, [bx]
    mov bx, [bx + 0x35]
    test bx, bx
    jz .skip
    mov bx, [bx]
    cmp byte [bx], 6
    jne .skip
    mov si, [bx]
    shr si, 8
%elif EVENT == 17
    ; The sale-price word pair is nonzero only when a credit occurred.
    mov si, [bp - 0x20]
    or si, [bp - 0x22]
    jz .skip
    mov si, FIELD
%elif EVENT == 18
    ; Shared drag-and-drop success branch. Skip services and paid transfers,
    ; which have their own hooks, and compare the actual container handles.
    cmp word [bp - 0x1c], 0
    jne .skip
    mov ax, [bp - 0x20]
    or ax, [bp - 0x22]
    or ax, [bp - 0x30]
    or ax, [bp - 0x32]
    jnz .skip
    mov dx, [bp - 0x0a]
    cmp dx, [EQUIPMENT]
    jne .map_container
    cmp word [bp - 8], 12
    ja .map_container
    mov bx, [DRAGGED_ITEM]
    test bx, bx
    jz .map_container
    mov bx, [bx]
    cmp byte [bx], 6
    jb .map_container
    cmp byte [bx], 14
    ja .map_container
    mov si, 9
    jmp .send
.map_container:
    cmp dx, [bp - 0x12]
    je .skip
    xor bx, bx
    mov bl, [PLAYER_Y]
    mov cl, 6
    shl bx, cl
    xor ax, ax
    mov al, [PLAYER_Y + 1]
    add bx, ax
    mov ax, bx
    shl bx, 1
    add bx, ax
    mov bl, [bx + FLOOR_OBJECT]
    xor bh, bh
    test bx, bx
    jz .skip
    shl bx, 1
    mov bx, [bx + OBJECT_HANDLES]
    mov bx, [bx]
    mov bx, [bx + 2]
    test bx, bx
    jz .skip
    mov si, 8
    cmp dx, bx
    je .send
    mov si, 7
    cmp [bp - 0x12], bx
    jne .skip
%elif EVENT == 20
%if FIELD
    mov ax, [bp + 8]
%else
    cmp ax, 4                 ; The next page of an active story.
    je .story
%endif
    cmp ax, 3
    je .story
%if CHAPTER == 1
    cmp ax, 1
    je .story
%endif
    jmp .skip
.story:
    mov si, FIELD
%elif EVENT == 21
    ; USER CreateWindow succeeded. Only the physical chest subtypes use
    ; this cue. The same routine also opens shops, bags and ground piles.
    cmp word [bp + 6], 0
    jne .skip
    mov bx, [bp + 8]
    test bx, bx
    jz .skip
    mov bx, [bx]
    cmp byte [bx], 0x10
    jne .skip
    mov al, [bx + 1]
    cmp al, 5
    je .chest
    sub al, 8
    cmp al, 1
    ja .skip
.chest:
    mov si, 10
%elif EVENT == 22
    ; The alternate open/close command has committed tile 0x10 or 0x11.
    mov si, 1
    cmp al, 0x11
    je .send
    inc si
%elif EVENT == 23
    ; The activation has finished and the native use-up flag is set.
    mov al, [di]
    mov si, 13
    cmp al, 1
    je .send
    mov si, 14
    cmp al, 2
    je .send
    mov si, 16
    cmp al, 0x11
    jne .skip
%elif EVENT == 24
    ; The fountain command has matched a fountain at the player's tile.
    cmp byte [bp - 5], 5
    jne .skip
    mov si, 15
%elif EVENT == 25
    ; Only an applied, nonlethal loss of HP is an injury cue.
    test ax, ax
    jle .skip
    cmp word [FIELD], 0
    jle .skip
    mov si, 18
%else
%if FIELD
    mov si, [FIELD]
%endif
%if EVENT == 5
    cmp si, 36
%elif CHAPTER == 1
    cmp si, 22
%else
    cmp si, 28
%endif
    jae .skip
%endif
.send:
%if EVENT == 17 || EVENT == 18 || (EVENT >= 21 && EVENT <= 25)
    mov bx, 14
    call publish
%elif EVENT != 8 && EVENT != 12 && EVENT != 13
    mov bx, EVENT
    call publish
%endif
.skip:
    pop es
    pop ds
    popa
    popf
%if EVENT == 15
    or ax, ax
    jnz short .native_hit
    jmp BRANCH_TARGET
.native_hit:
%else
    db OVERWRITTEN
%endif
    jmp SITE + OVERWRITTEN_SIZE
%endif

; BX is the event and SI is a numeric detail. No game memory crosses the bridge.
; Ignore an unavailable relay and never wait for the host to process a message.
%if MODE != 4
publish:
    push bx
    push si
    push cs
    push word relay_class
    xor ax, ax
    push ax
    push ax
    user_call find_relocation, 50
    pop si
    pop bx
    test ax, ax
    jz publish_return
    push ax
    push word AUDIO_MESSAGE
    push bx
    push word 0
    push si
    user_call post_relocation, 110
publish_return:
    ret

relay_class: db 'CotwAudioRedone', '0' + CHAPTER, 0
%endif
%if MODE == 1 || MODE == 4
audio_module: db 'COTAUD', '0' + CHAPTER, 0
%endif
%if MODE == 1
audio_dll: db 'COTAUD', '0' + CHAPTER, '.DLL', 0
audio_dll_end:
%endif
