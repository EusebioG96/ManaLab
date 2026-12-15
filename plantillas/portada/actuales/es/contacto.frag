<section class="seccion" id="contacto">
<div class="envoltura">
<div class="cab-sec">
<div class="eti">Contacto</div>
<h2>Escríbenos</h2>
<p>Dudas, errores o problemas con la suscripción. Respondemos por correo, normalmente en unos días.</p>
</div>
<form class="contacto" id="form-contacto">
<div class="rejilla-contacto">
<label><span>Nombre (opcional)</span><input autocomplete="name" maxlength="80" name="nombre"/></label>
<label><span>Correo</span><input autocomplete="email" maxlength="120" name="correo" required="" type="email"/></label>
</div>
<label><span>Tema</span>
<select name="tipo">
<option value="pregunta">Pregunta</option>
<option value="error">Error o fallo</option>
<option value="suscripcion">Suscripción o código de IA</option>
<option value="otro">Otro</option>
</select></label>
<label><span>Mensaje</span>
<textarea maxlength="3000" minlength="10" name="mensaje" required="" rows="6"></textarea></label>
<div aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden"><label>Web <input autocomplete="off" name="web" tabindex="-1"/></label></div>
<label class="casilla"><input name="privacidad" required="" type="checkbox"/>
<span><span>He leído la</span> <a href="/privacy/">política de privacidad</a> <span>y acepto que usen mi correo para responderme.</span></span></label>
<div><button class="boton prim" id="contacto-enviar" type="submit"><span>Enviar mensaje</span></button></div>
<p aria-live="polite" id="contacto-estado" role="status" style="margin:0"></p>
</form>
</div>
</section>
