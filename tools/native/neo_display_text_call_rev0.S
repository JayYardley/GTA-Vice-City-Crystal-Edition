/* Rev0 native font call at 0x1A8E4B: E8 50 E7 FF FF -> 0x1A75A0.
 * This wrapper is deliberately not installed by the smoke/failed pilot
 * builders. It needs a qualified draw scope and matched action binding.
 * Preserve the original five cdecl args except the temporary string arg. */
.intel_syntax noprefix
.code32
.text
.global ce_rev0_display_text_call
ce_rev0_display_text_call:
    pushfd
    pushad
    mov eax, [esp+44]
    push eax
    push ebx
    call ce_rev0_display_text_substitute
    add esp, 8
    mov [esp+44], eax
    popad
    popfd
    jmp 0x1a75a0
.section .note.GNU-stack,"",@progbits
