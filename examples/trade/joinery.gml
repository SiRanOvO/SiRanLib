function joinery_Quote(_event) {
    var _reply = joinery_Request("amber:price", 1, {quantity:3});
    if (_reply.status == "ok") show_debug_message("joinery | 3 planks = " + string(_reply.value));
}

function joinery_OnReady() {
    // The supplier may already be ready or may register later.
    joinery_Listen("amber:open", "quote", joinery_Quote);
    joinery_Quote(undefined);
}
