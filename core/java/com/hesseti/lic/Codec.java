package com.hesseti.lic;

/** Crockford Base32: no I, L, O, U — easy to read out loud and type on a phone. */
public final class Codec {

    private static final String ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";

    private Codec() { }

    public static String encode(byte[] data) {
        StringBuilder sb = new StringBuilder();
        int buffer = 0;
        int bits = 0;
        for (int i = 0; i < data.length; i++) {
            buffer = (buffer << 8) | (data[i] & 0xFF);
            bits += 8;
            while (bits >= 5) {
                sb.append(ALPHABET.charAt((buffer >>> (bits - 5)) & 31));
                bits -= 5;
            }
        }
        if (bits > 0) {
            sb.append(ALPHABET.charAt((buffer << (5 - bits)) & 31));
        }
        return sb.toString();
    }

    /** @return decoded bytes, or null when the text is not a valid code of the expected size. */
    public static byte[] decode(String text, int byteCount) {
        if (text == null) return null;
        String s = normalize(text);
        if (s.length() == 0) return null;
        int needChars = (byteCount * 8 + 4) / 5;
        if (s.length() != needChars) return null;

        byte[] out = new byte[byteCount];
        int buffer = 0;
        int bits = 0;
        int pos = 0;
        for (int i = 0; i < s.length(); i++) {
            int v = ALPHABET.indexOf(s.charAt(i));
            if (v < 0) return null;
            buffer = (buffer << 5) | v;
            bits += 5;
            if (bits >= 8) {
                out[pos++] = (byte) ((buffer >>> (bits - 8)) & 0xFF);
                bits -= 8;
            }
        }
        if (pos != byteCount) return null;
        int mask = (1 << bits) - 1;
        if (bits > 0 && (buffer & mask) != 0) return null;
        return out;
    }

    public static String normalize(String text) {
        if (text == null) return "";
        StringBuilder sb = new StringBuilder();
        String up = text.toUpperCase(java.util.Locale.US);
        for (int i = 0; i < up.length(); i++) {
            char c = up.charAt(i);
            if (c == 'I' || c == 'L') c = '1';
            else if (c == 'O') c = '0';
            if (c == ' ' || c == '-' || c == '_' || c == '.' || c == '\t' || c == '\n' || c == '\r') continue;
            sb.append(c);
        }
        return sb.toString();
    }

    /** Groups a code into chunks of 4 for display and typing: ABCD-EFGH-IJKM. */
    public static String group(String code, int size) {
        if (code == null) return "";
        String s = normalize(code);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            if (i > 0 && i % size == 0) sb.append('-');
            sb.append(s.charAt(i));
        }
        return sb.toString();
    }
}
