from django.core.exceptions import ValidationError


def validate_cedula_ec(value):
    value = str(value).strip()
    if not value.isdigit():
        raise ValidationError("La cédula solo debe contener números.")
    if len(value) != 10:
        raise ValidationError("La cédula debe tener exactamente 10 dígitos.")

    province = int(value[:2])
    if province < 1 or province > 24:
        raise ValidationError("Código de provincia inválido.")

    third_digit = int(value[2])
    if third_digit >= 6:
        raise ValidationError("El tercer dígito de la cédula es inválido.")

    coefficients = [2, 1, 2, 1, 2, 1, 2, 1, 2]
    total = 0
    for i, coef in enumerate(coefficients):
        val = int(value[i]) * coef
        if val >= 10:
            val -= 9
        total += val

    verifier = (10 - (total % 10)) % 10
    if verifier != int(value[9]):
        raise ValidationError("La cédula ecuatoriana no es válida.")
