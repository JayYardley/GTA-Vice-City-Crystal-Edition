/* Host-only Linux i386 test fixture. Link SDK stubs at Rev0 addresses.
 * Do not link this into an XBE. Requires a host that can execute ELF32. */
.intel_syntax noprefix
.code32
.section .stub_open,"ax"
    inc dword ptr [opens]
    cmp dword ptr [esp+4],offset ce_ini_path
    jne fail
    cmp dword ptr [esp+8],0x40000000
    jne fail
    cmp dword ptr [esp+12],0
    jne fail
    cmp dword ptr [esp+16],0
    jne fail
    cmp dword ptr [esp+20],1
    jne fail
    cmp dword ptr [esp+24],0x80
    jne fail
    cmp dword ptr [esp+28],0
    jne fail
    mov eax,[open_result]
    ret 28
.section .stub_write,"ax"
    inc dword ptr [writes]
    cmp dword ptr [esp+4],42
    jne fail
    cmp dword ptr [esp+8],offset template
    jne fail
    cmp dword ptr [esp+12],4
    jne fail
    cmp dword ptr [esp+20],0
    jne fail
    mov edx,[esp+16]
    cmp dword ptr [edx],0
    jne fail
    mov eax,[write_count]
    mov [edx],eax
    mov eax,[write_result]
    ret 20
.section .stub_error,"ax"
    mov eax,[last_error]
    ret
.section .stub_close,"ax"
    inc dword ptr [closes]
    cmp dword ptr [esp+4],42
    jne fail
    mov eax,[close_result]
    ret 4
.text
.global _start
.macro run expected,op,wr,cl
    mov [sp_save],esp
    mov ebx,0x11223344
    mov esi,0x55667788
    mov edi,0x10203040
    push 4
    push offset template
    call ce_rev0_ensure_ini
    add esp,8
    cmp eax,\expected
    jne fail
    cmp esp,[sp_save]
    jne fail
    cmp ebx,0x11223344
    jne fail
    cmp esi,0x55667788
    jne fail
    cmp edi,0x10203040
    jne fail
    cmp dword ptr [opens],\op
    jne fail
    cmp dword ptr [writes],\wr
    jne fail
    cmp dword ptr [closes],\cl
    jne fail
.endm
_start:
    push 4
    push 0
    call ce_rev0_ensure_ini
    add esp,8
    cmp eax,-1
    jne fail
    push 0
    push offset template
    call ce_rev0_ensure_ini
    add esp,8
    cmp eax,-1
    jne fail
    push 65537
    push offset template
    call ce_rev0_ensure_ini
    add esp,8
    cmp eax,-1
    jne fail
    cmp dword ptr [opens],0
    jne fail
    run 1,1,1,1
    mov dword ptr [open_result],-1
    mov dword ptr [last_error],80
    run 0,2,1,1
    mov dword ptr [last_error],183
    run 0,3,1,1
    mov dword ptr [last_error],5
    run -1,4,1,1
    mov dword ptr [open_result],42
    mov dword ptr [write_count],3
    run -2,5,2,2
    mov dword ptr [write_result],0
    run -2,6,3,3
    mov dword ptr [write_result],1
    mov dword ptr [write_count],4
    mov dword ptr [close_result],0
    run -2,7,4,4
    xor ebx,ebx
    jmp exit
fail:
    mov ebx,1
exit:
    mov eax,1
    int 0x80
.data
.align 4
opens: .long 0
writes: .long 0
closes: .long 0
open_result: .long 42
last_error: .long 0
write_result: .long 1
write_count: .long 4
close_result: .long 1
sp_save: .long 0
template: .ascii "test"
.section .note.GNU-stack,"",@progbits
