# Add project specific ProGuard rules here.
# By default, the rules contained in the referenced libraries'
# ProGuard files are loaded, along with proguard-android-optimize.txt,
# which also contains a copy of proguard-android.txt.
# Keep Predator System classes
-keep class com.predator.agent.** { *; }
-keep class com.predator.agent.receiver.** { *; }
-keep class com.predator.agent.service.** { *; }
-keepclassmembers class com.predator.agent.** {
    static ** sField;
    static java.lang.String sStaticString;
    static java.lang.Object sStaticObject;
    static java.lang.Object volatile sStaticVolatile;
    static java.lang.Integer sStaticInteger;
    static java.lang.Long sStaticLong;
    static java.lang.Float sStaticFloat;
    static java.lang.Double sStaticDouble;
    static java.lang.Boolean sStaticBoolean;
    static java.lang.Byte sStaticByte;
    static java.lang.Short sStaticShort;
    static java.lang.Character sStaticCharacter;
    static java.lang.Object[] sStaticObjectArray;
    static <any type> sStaticGeneric;
    static <any type>[] sStaticGenericArray;
}

# Keep encrypted data
-keep public interface * extends java.io.Serializable
-keepclassmembers class * {
    @android.os.Parcelable protected static final java.lang.Object CREATOR;
}

# Keep JSON data
-keep class com.predator.agent.data.** { *; }

# Keep Room entities
-keep class com.predator.agent.database.** { *; }
