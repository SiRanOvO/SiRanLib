function @LANGUAGE@() {
    var _language = variable_global_get("__ALL_LANGS__")[variable_global_get("__LANG_ENUM")];
    return (_language == "chinese_simplified" || _language == "chinese_traditional")@RESULT@;
}
