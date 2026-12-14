<section class="seccion" id="contacto">
<div class="envoltura">
<div class="cab-sec">
<div class="eti">Contact</div>
<h2>Write to us</h2>
<p>Questions, bugs or subscription problems. We reply by email, usually within a few days.</p>
</div>
<form class="contacto" id="form-contacto">
<div class="rejilla-contacto">
<label><span>Name (optional)</span><input autocomplete="name" maxlength="80" name="nombre"/></label>
<label><span>Email</span><input autocomplete="email" maxlength="120" name="correo" required="" type="email"/></label>
</div>
<label><span>Topic</span>
<select name="tipo">
<option value="pregunta">Question</option>
<option value="error">Bug or error</option>
<option value="suscripcion">Subscription or AI code</option>
<option value="otro">Other</option>
</select></label>
<label><span>Message</span>
<textarea maxlength="3000" minlength="10" name="mensaje" required="" rows="6"></textarea></label>
<div aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden"><label>Web <input autocomplete="off" name="web" tabindex="-1"/></label></div>
<label class="casilla"><input name="privacidad" required="" type="checkbox"/>
<span><span>I have read the</span> <a href="/privacy/">privacy policy</a> <span>and agree that my email is used to reply to me.</span></span></label>
<div><button class="boton prim" id="contacto-enviar" type="submit"><span>Send message</span></button></div>
<p aria-live="polite" id="contacto-estado" role="status" style="margin:0"></p>
</form>
</div>
</section>
