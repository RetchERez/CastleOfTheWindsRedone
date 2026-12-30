; Walls: brick everywhere in castles, rock in the mine, also past the map edge and in the map window.
; Replaces the Graphics Overhaul terrain painter; it reuses that painter's outdoor pictures.
BITS 16
CPU 286
org ORIGIN

dw draw_row, draw_cell, draw_diagonal, draw_rectangle.stretch_import, draw_rectangle.rect_visible_import, draw_diagonal.stretch_import, draw_rectangle.map_mode_import
dw map_run.stretch_import, map_run.bitmap_import, map_run.brush_import, map_run.text_import, map_run.back_import
dw map_run.fill_import, map_run.back_again, map_run.text_again, map_run.delete_brush, map_run.delete_bitmap
dw map_run.save_import, map_run.device_import, map_run.mode_import, map_run.window_import, map_run.viewport_import, map_run.restore_import, outside.fill_import

draw_row:
    cmp word [bp + 2], DISCOVERED_RUN_RETURN
    je .ours
    cmp word [bp + 2], OUTSIDE_RUN_RETURN
    jne .stock
    push bx
    mov bx, [bp + 6]
    cmp bx, [BRUSHES + 2]
    pop bx
    je .outside
    push bx
    mov bx, [bp + 6]
    cmp bx, [WHITE]
    pop bx
    jne .stock
.outside:
    call outside
    jmp ROW_FILL_RETURN
.ours:
    push bx
    mov bx, [bp + 0x0e]             ; top edge
    sar bx, 5
    add bx, [SCROLL_ROW]
    push word [bp + 0x10]
    push word [bp + 6]
    lea ax, [bp - 10]
    push ax
    push word [bp + 10]
    push bx
    call draw_rectangle
    pop bx
    test ax, ax
    jz .stock
    jmp ROW_FILL_RETURN
.stock:
    push word [bp + 0x10]
    jmp ROW_FILL_SITE + 3

; Past the map edge: wall beside explored squares, black beside unexplored ones.
; Outdoors, where the original left white, the grass, road, water or rock at the edge goes on.
outside:
    pusha
    mov di, [bp + 10]               ; x in world cells
    mov bx, [bp + 0x0e]
    sar bx, 5
    add bx, [SCROLL_ROW]            ; y
    push word [bp - 4]              ; rectangle, one square wide
    push word [bp - 10]
    push word [bp - 8]
    push word [bp - 10]
    mov si, sp
    add word [ss:si + 4], 32
.square:
    cmp di, [bp + 8]
    jge near .end
    mov ax, di                      ; nearest square on the map
    test ax, ax
    jns .left
    xor ax, ax
.left:
    cmp ax, [WIDTH]
    jl .right
    mov ax, [WIDTH]
    dec ax
.right:
    mov cx, bx
    test cx, cx
    jns .top
    xor cx, cx
.top:
    cmp cx, [HEIGHT]
    jl .bottom
    mov cx, [HEIGHT]
    dec cx
.bottom:
    shl cx, 6
    add cx, ax
    imul cx, cx, 3
    mov ax, [bp + 6]
    cmp ax, [BRUSHES + 2]
    je .indoors
    push bx
    mov bx, cx
    mov bl, [bx + MAP]
    cmp bl, 0x10                    ; a border of two kinds of ground, or something that stands there
    jae .grass
    xor bh, bh
    shl bx, 2
    mov bl, [cs:bx + TERRAIN]
    and bx, 0x7f
    cmp bl, 4
    jb .grass
    cmp bl, 9
    jbe .known
.grass:
    mov bx, 5
.known:
    shl bx, 1
    mov ax, [bx + BRUSHES]
    pop bx
    push ax
    push word [bp + 0x10]
    push ax
    push si
    push di
    push bx
    call edge_square
    pop cx
    test ax, ax
    jnz near .advance
    mov ax, cx
    jmp short .plain
.indoors:
    push bx
    mov bx, cx
    test byte [bx + MAP + 1], 2
    pop bx
    mov ax, [UNSEEN]
    jz .plain
    push word [bp + 0x10]
    push word [bp + 6]
    push si
    push di
    push bx
    call draw_rectangle
    test ax, ax
    jnz .advance
    mov ax, [bp + 6]
.plain:
    push bx
    push word [bp + 0x10]
    push ss
    push si
    push ax
db 0x9a
.fill_import: dw 0xffff, 0
    pop bx
.advance:
    add word [ss:si], 32
    add word [ss:si + 4], 32
    inc di
    jmp .square
.end:
    add sp, 8
    popa
    ret

db "Edge 1"
edge_square:                        ; Time & Weather takes over here to give the square its light
    jmp strict near draw_rectangle

draw_cell:
    push bx
    mov bx, [bp + 0x0e]
    test byte [bx + 1], 2
    pop bx
    jz .stock
    push word [bp + 0x0c]
    push si
    lea ax, [bp - 0x22]
    push ax
    push word [bp - 0x12]
    push word [bp - 0x14]
    call draw_rectangle
    test ax, ax
    jz .stock
    jmp CELL_FILL_RETURN
.stock:
    push word [bp + 0x0c]
    jmp CELL_FILL_SITE + 3

; Carry set on the rock floors.
is_cave:
    cmp word [LEVEL], CAVE_FIRST
    jb .no
    cmp word [LEVEL], CAVE_END
    ret
.no:
    clc
    ret

; dx = x, cx = y in world cells; returns bx = offset of the picture.
cave_tile:
    mov bx, cx
    and bx, 1
    shl bx, 1
    and dx, 1
    add bx, dx
    imul bx, bx, 616
    add bx, cave
    ret

draw_rectangle:
    push bp
    mov bp, sp
    sub sp, 20
    pusha
    push es
    cmp word [DEVICE_COLORS], 2
    jbe .fail
    mov bx, [bp + 10]
    test bx, bx
    jz .fail
    xor di, di
    cmp bx, [BRUSHES + 2]
    je .material
    inc di
    cmp bx, [BRUSHES + 8]
    je .material
    inc di
    cmp bx, [BRUSHES + 10]
    je .material
    inc di
    cmp bx, [BRUSHES + 16]
    je .material
    inc di
    cmp bx, [BRUSHES + 18]          ; mountains
    jne near .fail
.material:
    mov [bp - 2], di
    mov si, [bp + 8]
    mov ax, [ss:si + 2]
    mov [bp - 6], ax
    add ax, 32
    cmp ax, [ss:si + 6]
    jne .fail
    mov ax, [ss:si]
    mov [bp - 4], ax
    mov dx, [ss:si + 4]
    mov [bp - 8], dx
    sub dx, ax
    jle .fail
    cmp dx, 64 * 32
    ja .fail
    test dx, 31
    jnz .fail
    mov ax, [bp + 6]
    mov [bp - 10], ax
    push word [bp + 12]
db 0x9a
.map_mode_import: dw 0xffff, 0
    cmp ax, 1
    je near .next_tile
    cmp word [bp - 2], 0            ; the map window: outdoor colours stay plain
    jne .fail
    push word [bp + 12]
    push word [bp + 8]
    call map_run
    jmp .finish

.next_tile:
    cmp word [bp - 2], 0
    jne .hash
    call is_cave
    jnc .hash
    mov dx, [bp - 10]
    mov cx, [bp + 4]
    call cave_tile
    jmp short .paint
.hash:
    imul ax, word [bp - 10], 0x61c9
    imul dx, word [bp + 4], 0x51e7
    xor ax, dx
    imul dx, word [LEVEL], 0x251d
    xor ax, dx
    xor al, ah
    mov bx, [bp - 2]
    test bx, bx
    jz .masonry
    cmp bl, 4
    jne .outdoors
    and ax, 3
    imul bx, ax, 616
    add bx, slopes
    jmp short .paint
.outdoors:
    and ax, 1
    shl bx, 1
    add bx, ax
    add bx, 2
    jmp short .bitmap
.masonry:
    cmp al, 176                     ; clean, weathered, cracked; the bright stone is gone
    jb .bitmap
    inc bx
    cmp al, 236
    jb .bitmap
    inc bx
.bitmap:
    shl bx, 1
    mov bx, [cs:MATERIALS + bx]
.paint:
    push word [bp + 12]
    push word [bp - 4]
    push word [bp - 6]
    push word 32
    push word 32
    push word 0
    push word 0
    push word 32
    push word 32
    push cs
    lea ax, [bx + 104]
    push ax
    push cs
    push bx
    push word 0
    push word 0x00cc
    push word 0x0020
db 0x9a
.stretch_import: dw 0xffff, 0
    test ax, ax
    jg .painted
    js .fail
    mov ax, [bp - 4]
    mov [bp - 20], ax
    add ax, 32
    mov [bp - 16], ax
    mov ax, [bp - 6]
    mov [bp - 18], ax
    add ax, 32
    mov [bp - 14], ax
    push word [bp + 12]
    push ss
    lea ax, [bp - 20]
    push ax
db 0x9a
.rect_visible_import: dw 0xffff, 0
    test ax, ax
    jnz .fail
.painted:
    inc word [bp - 10]
    add word [bp - 4], 32
    mov ax, [bp - 4]
    cmp ax, [bp - 8]
    jl .next_tile
    mov ax, 1
    jmp short .finish
.fail:
    xor ax, ax
.finish:
    mov [bp - 12], ax
    pop es
    popa
    mov ax, [bp - 12]
    mov sp, bp
    pop bp
    ret 10

; Map window: draw one run of wall squares. The rock is not shrunk with the map: it is
; drawn at its normal size from one picture of 512 x 64 pixels, so it stays calm.
; Returns zero after a failed draw, so the plain wall is drawn instead.
map_run:                            ; hdc, rectangle
    push bp
    mov bp, sp
    push si
    push di
    mov si, [bp + 4]
    call is_cave
    jnc near .brick
    push word [bp + 6]
db 0x9a
.save_import: dw 0xffff, 0
    mov di, ax
    push word [bp + 6]
    push ss
    push si
    push word 2
db 0x9a
.device_import: dw 0xffff, 0
    push word [bp + 6]
    push word 1                     ; MM_TEXT
db 0x9a
.mode_import: dw 0xffff, 0
    push word [bp + 6]
    push word 0
    push word 0
db 0x9a
.window_import: dw 0xffff, 0
    push word [bp + 6]
    push word 0
    push word 0
db 0x9a
.viewport_import: dw 0xffff, 0
.row:
    mov cx, [ss:si + 2]
    mov bx, [ss:si + 6]
    sub bx, cx                      ; height left
    jle .drawn
    and cx, 63
    mov ax, 64
    sub ax, cx
    cmp bx, ax
    jbe .tall
    mov bx, ax
.tall:                              ; bx = height, cx = first line inside the picture
    push word [ss:si]
.next:
    mov dx, [ss:si]
    mov ax, [ss:si + 4]
    sub ax, dx
    jle .row_done
    and dx, 511
    push cx
    mov cx, 512
    sub cx, dx
    cmp cx, ax
    jbe .wide
    mov cx, ax
.wide:                              ; cx = width, dx = first column
    pop ax                          ; first line
    push ax
    push bx
    push cx
    push word [bp + 6]
    push word [ss:si]
    push word [ss:si + 2]
    push cx
    push bx
    push dx
    neg ax
    add ax, 64
    sub ax, bx                      ; pictures are stored bottom line first
    push ax
    push cx
    push bx
    push cs
    push word strips + 104
    push cs
    push word strips
    push word 0
    push word 0x00cc
    push word 0x0020
db 0x9a
.stretch_import: dw 0xffff, 0
    pop ax
    add [ss:si], ax
    pop bx
    pop cx
    jmp .next
.row_done:
    pop word [ss:si]
    add [ss:si + 2], bx
    jmp .row
.drawn:
    push word [bp + 6]
    push di
db 0x9a
.restore_import: dw 0xffff, 0
    mov ax, 1
.done:
    pop di
    pop si
    pop bp
    ret 4

; Bricks come from an 8 x 8 pattern, which stays sharp at any map size.
.brick:
    push word 8
    push word 8
    push word 1
    push word 1
    push cs
    push word brick_pattern
db 0x9a
.bitmap_import: dw 0xffff, 0
    test ax, ax
    jz .done
    mov di, ax                      ; bitmap
    push ax
db 0x9a
.brush_import: dw 0xffff, 0
    push ax                         ; brush, on the stack until the end
    test ax, ax
    jz .free
    push word [bp + 6]
    push word 0x0080
    push word 0x8080
db 0x9a
.text_import: dw 0xffff, 0
    push dx
    push ax
    push word [bp + 6]
    push word 0x00c0
    push word 0xc0c0
db 0x9a
.back_import: dw 0xffff, 0
    push dx
    push ax
    push word [bp + 6]
    push ss
    push si
    push word [bp - 6]
db 0x9a
.fill_import: dw 0xffff, 0
    pop ax
    pop dx
    push word [bp + 6]
    push dx
    push ax
db 0x9a
.back_again: dw 0xffff, 0
    pop ax
    pop dx
    push word [bp + 6]
    push dx
    push ax
db 0x9a
.text_again: dw 0xffff, 0
    push word [bp - 6]
db 0x9a
.delete_brush: dw 0xffff, 0
.free:
    push di
db 0x9a
.delete_bitmap: dw 0xffff, 0
    pop ax                          ; not zero when a brush was made
    jmp .done

; 0 = dark grey, 1 = light grey; one word per row
brick_pattern: db 0x00,0, 0x7f,0, 0x7f,0, 0x7f,0, 0x00,0, 0xf7,0, 0xf7,0, 0xf7,0

; Diagonal walls 1-8. BX holds twice the picture number, AX the game's own picture.
; On rock floors, build the same shape with rock in place of brick and draw that.
draw_diagonal:
    call is_cave
    jnc .stock
    cmp bx, 2
    jb .stock
    cmp bx, 16
    ja .stock
    pusha
    mov dx, [bp - 0x12]
    mov cx, [bp - 0x14]
    mov si, bx
    call cave_tile
    mov di, bx                      ; rock header
    dec si
    dec si
    shl si, 8                       ; (number - 1) * 512
    add si, diagonals
    mov cx, [bp - 0x0e]             ; not zero in the map window
    push bp
    sub sp, 512
    mov bp, sp
    xor bx, bx
.pixels:
    mov al, [cs:si + bx]            ; colour 1 marks wall
    mov ah, [cs:di + bx + 104]
    jcxz .cracks
    mov ah, 0x77                    ; plain dark stone, shrunk cracks look busy
.cracks:
    mov dl, al
    and dl, 0xf0
    cmp dl, 0x10
    jne .low
    mov dl, ah
    and dl, 0xf0
    and al, 0x0f
    or al, dl
.low:
    mov dl, al
    and dl, 0x0f
    cmp dl, 1
    jne .store
    and ah, 0x0f
    and al, 0xf0
    or al, ah
.store:
    mov [bp], al
    inc bp
    inc bx
    cmp bx, 512
    jb .pixels
    mov si, sp
    mov bp, [bp]                    ; the saved frame, just above the picture
    push word [bp + 0x0c]
    push word [bp + 8]
    push word [bp + 6]
    push word 32
    push word 32
    push word 0
    push word 0
    push word 32
    push word 32
    push ss
    push si
    push cs
    push di
    push word 0
    push word 0x00cc
    push word 0x0020
db 0x9a
.stretch_import: dw 0xffff, 0
    add sp, 514
    popa
    jmp DIAGONAL_RETURN
.stock:
    push word [bp + 0x0c]
    jmp DIAGONAL_SITE + 3

; cave (4 pictures) and diagonals (8 x 512 bytes) and the map rock (512 x 64) follow
