"""Key, request and certificate facts with the `cryptography` package that the function artifact pins. Nothing is written."""
import hashlib

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


def new_request(common_name):
    """(key, certificate request), both PEM. RSA 2048, because API Gateway and CloudFront both accept it."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    request = x509.CertificateSigningRequestBuilder().subject_name(name).sign(key, hashes.SHA256())
    return (key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()),
            request.public_bytes(serialization.Encoding.PEM))


def spki(public_key):
    return public_key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)


def facts(certificate, key):
    row = x509.load_pem_x509_certificate(certificate.encode())
    usage = row.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
    basic = row.extensions.get_extension_for_class(x509.BasicConstraints).value
    return {"common_name": row.subject.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value,
            "client_auth_only": list(usage) == [ExtendedKeyUsageOID.CLIENT_AUTH], "is_authority": basic.ca,
            "key_matches": spki(row.public_key()) == spki(serialization.load_pem_private_key(key, password=None).public_key()),
            "certificate_sha256": hashlib.sha256(row.public_bytes(serialization.Encoding.DER)).hexdigest(),
            "spki_sha256": hashlib.sha256(spki(row.public_key())).hexdigest(), "not_after": row.not_valid_after_utc.isoformat()}
