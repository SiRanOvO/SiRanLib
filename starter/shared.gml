// Called once when SiRanLib becomes available, including after re-enabling the library.
function @MOD@_OnReady() {
    var _wood = @MOD@_Item("tinkerlands:wood");
    if (!is_undefined(_wood)) show_debug_message("@MOD@ | tinkerlands:wood = " + _wood.label);
}
