; The attribute rules of Rebalanced, shared by every place that uses them.
; Below 32 they are the original's. Above it every step counts from 32 on, and where the original
; gave more (very high values) the original's number is kept, so nobody is worse off.

%macro bonus 4                      ; name, points per step, original start, original points per step
%1:                                 ; AX = attribute, returns AX, other registers kept
    push bx
    push cx
    push dx
    mov bx, ax
    sub ax, 32
    jl %%low
    mov cx, %2
    cwd
    idiv cx
    sub bx, %3
    jle %%done
    xchg ax, bx
    mov cx, %4
    cwd
    idiv cx
    cmp ax, bx
    jge %%done
    mov ax, bx
    jmp short %%done
%%low:
    mov cx, 4
    cwd
    idiv cx
%%done:
    pop dx
    pop cx
    pop bx
    ret
%endmacro
