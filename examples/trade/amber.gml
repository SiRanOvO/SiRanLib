function amber_Price(_order) {
    return _order.quantity * 7;
}

function amber_OnReady() {
    amber_Provide("price", 1, amber_Price);
    amber_Emit("amber:open", undefined);
}
