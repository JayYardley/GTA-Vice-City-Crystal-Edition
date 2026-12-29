/* Explicit route bridges, NOT drop-in hooks. EAX native logical name,
 * EDX private scope (zero ONLY for explicitly native operation),
 * [ESP+4] original mode. Caller cleans mode. Native enumeration must
 * establish EDX=0 regardless of any pending foreign selection.
 */
.intel_syntax noprefix
.code32
.text
.global crystal_validation_route, crystal_gameplay_route
crystal_validation_route:
    mov ecx, 1
    jmp .Lroute
crystal_gameplay_route:
    mov ecx, 2
.Lroute:
    test edx, edx
    jz native_shared_open
    push ebp
    mov ebp, esp
    push ebx
    push esi
    mov ebx, edx
    push ecx
    push edx
    call crystal_take_read
    add esp, 8
    test eax, eax
    jz .Lexit
    mov edx, eax
    push dword ptr [ebp+8]
    call crystal_route_read
    add esp, 4
    mov esi, eax
    push eax
    push ebx
    call crystal_note_open
    add esp, 8
    mov eax, esi
.Lexit:
    pop esi
    pop ebx
    pop ebp
    ret
.section .note.GNU-stack,"",@progbits
