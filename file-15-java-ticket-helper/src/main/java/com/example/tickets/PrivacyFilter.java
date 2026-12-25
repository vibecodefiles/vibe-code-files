package com.example.tickets;

import java.util.regex.Pattern;
import org.springframework.stereotype.Component;

/** Hides common private details before a message leaves the app. It cannot find every name or address. */
@Component
public class PrivacyFilter {

    private static final Pattern EMAIL = Pattern.compile("[\\w.+-]+@[\\w-]+(?:\\.[\\w-]+)+");
    private static final Pattern CARD = Pattern.compile("(?<!\\d)\\d(?:[ -]?\\d){12,18}(?!\\d)");
    private static final Pattern PHONE = Pattern.compile("(?<![\\w#])\\+?\\(?\\d(?:[ ().-]{0,2}\\d){8,14}(?!\\d)");

    public String clean(String text) {
        text = EMAIL.matcher(text).replaceAll("[email]");
        text = CARD.matcher(text).replaceAll("[card number]");
        return PHONE.matcher(text).replaceAll("[phone]");
    }
}
