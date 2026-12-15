.intel_syntax noprefix
.code32
.text
.global _start
_start:
    mov ebx, esp
    mov eax, 0x12345678
    mov edx, 4
    stc
    push 0x80
    call ce_rev0_neo_input_gate
    jnc fail
    cmp esp, ebx
    jne fail
    cmp dword ptr [native_count], 1
    jne fail
    cmp dword ptr [ce_neo_actions], 0
    jne fail
    mov dword ptr [ce_neo_owner], eax
    stc
    push 0x80
    call ce_rev0_neo_input_gate
    jnc fail
    cmp esp, ebx
    jne fail
    cmp eax, 0x12345678
    jne fail
    cmp edx, 4
    jne fail
    cmp dword ptr [ce_neo_actions], 16
    jne fail
    mov edx, 5
    push 0x80
    call ce_rev0_neo_input_gate
    cmp dword ptr [ce_neo_actions], 48
    jne fail
    mov edx, 32
    push 0x80
    call ce_rev0_neo_input_gate
    cmp dword ptr [ce_neo_actions], 48
    jne fail
    cmp dword ptr [native_count], 1
    jne fail
    mov eax, 0x87654321
    mov edx, 0
    push 0x80
    call ce_rev0_neo_input_gate
    cmp esp, ebx
    jne fail
    cmp dword ptr [native_count], 2
    jne fail
    cmp dword ptr [ce_neo_actions], 48
    jne fail
    xor ebx, ebx
    jmp exit
fail:
    mov ebx, 1
exit:
    mov eax, 1
    int 0x80
.section .native_stub,"ax"
    pushfd
    inc dword ptr [native_count]
    popfd
    ret 4
.data
native_count: .long 0
.section .note.GNU-stack,"",@progbits
